"""Evidence acquisition, retrieval, and integrity verification API router."""

from __future__ import annotations

import io
import logging
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from models.case import Case
from models.user import User
from routers.deps import check_case_access, get_current_active_user, log_audit, require_role
from schemas.evidence import (
    AIResultResponse,
    EvidenceDetailResponse,
    EvidenceMetadataResponse,
    EvidenceResponse,
)
from services.custody import get_custody_chain, record_custody_event
from services.evidence import (
    get_evidence,
    process_evidence_upload,
    retrieve_evidence_file,
    verify_evidence_integrity,
)
from services.ledger import LedgerEmulator

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/upload", response_model=EvidenceResponse, status_code=status.HTTP_201_CREATED)
async def upload_evidence(
    file: UploadFile = File(...),
    case_id: str = Form(...),
    source_info: Optional[str] = Form(""),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("admin", "lead_investigator", "investigator")),
):
    """Upload, hash, extract, encrypt, and register a new forensic evidence item."""
    if case_id.isdigit():
        stmt = select(Case).where((Case.id == int(case_id)) | (Case.case_id == case_id))
    else:
        stmt = select(Case).where(Case.case_id == case_id)
    case_q = await db.execute(stmt)
    case_obj = case_q.scalars().first()
    if not case_obj:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Case not found")

    await check_case_access(case_obj.id, current_user, db)

    evidence = await process_evidence_upload(
        db=db,
        file=file,
        case_id=case_obj.id,
        user_id=current_user.id,
        source_info=source_info or "",
    )
    await log_audit(
        db,
        current_user.id,
        "EVIDENCE_UPLOADED",
        f"Uploaded {evidence.evidence_id} ({evidence.filename}) to {case_obj.case_id}",
    )
    return EvidenceResponse.model_validate(evidence)


@router.get("/{evidence_id}", response_model=EvidenceResponse)
async def get_evidence_metadata(
    evidence_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Retrieve basic evidence record metadata if authorized."""
    evidence = await get_evidence(db, evidence_id)
    if current_user.role not in {"admin", "auditor"}:
        await check_case_access(evidence.case_id, current_user, db)
    return EvidenceResponse.model_validate(evidence)


@router.get("/{evidence_id}/detail", response_model=EvidenceDetailResponse)
async def get_evidence_detail(
    evidence_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Retrieve full evidence details: record, extracted metadata, AI result, and custody chain."""
    evidence = await get_evidence(db, evidence_id)
    if current_user.role not in {"admin", "auditor"}:
        await check_case_access(evidence.case_id, current_user, db)

    custody = await get_custody_chain(db, evidence.id)
    latest_ai = evidence.ai_results[-1] if evidence.ai_results else None
    return EvidenceDetailResponse(
        evidence=EvidenceResponse.model_validate(evidence),
        metadata=EvidenceMetadataResponse.model_validate(evidence.metadata_record)
        if evidence.metadata_record
        else None,
        ai_result=AIResultResponse.model_validate(latest_ai) if latest_ai else None,
        custody_events=[
            {
                "event_id": c.event_id,
                "action": c.action,
                "actor_id": c.actor_id,
                "details": c.details,
                "evidence_hash": c.evidence_hash,
                "timestamp": c.timestamp.isoformat(),
            }
            for c in custody
        ],
    )


@router.get("/{evidence_id}/download")
async def download_evidence(
    evidence_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Decrypt and verify SHA-256 integrity before streaming evidence to authorized user."""
    evidence = await get_evidence(db, evidence_id)
    if current_user.role != "admin":
        await check_case_access(evidence.case_id, current_user, db)

    data, filename = await retrieve_evidence_file(db, evidence_id, current_user.id)
    await log_audit(
        db,
        current_user.id,
        "EVIDENCE_DOWNLOADED",
        f"Downloaded verified copy of {evidence.evidence_id}",
    )
    return StreamingResponse(
        io.BytesIO(data),
        media_type="application/octet-stream",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/verify/{evidence_id}")
async def verify_evidence(
    evidence_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Verify stored evidence integrity against its registered SHA-256 hash."""
    evidence = await get_evidence(db, evidence_id)
    if current_user.role not in {"admin", "auditor"}:
        await check_case_access(evidence.case_id, current_user, db)

    result = await verify_evidence_integrity(db, evidence_id)
    case_q = await db.execute(select(Case).where(Case.id == evidence.case_id))
    case_obj = case_q.scalars().first()

    await record_custody_event(
        db=db,
        evidence_id=evidence.id,
        case_id=evidence.case_id,
        actor_id=current_user.id,
        action="INTEGRITY_VERIFIED",
        details=f"Integrity check {'PASSED' if result['is_valid'] else 'FAILED'}",
        evidence_hash=result["computed_hash"],
    )

    ledger = LedgerEmulator(db)
    await ledger.add_transaction(
        evidence_id=evidence.evidence_id,
        case_id=case_obj.case_id if case_obj else str(evidence.case_id),
        operation="INTEGRITY_VERIFIED",
        evidence_hash=result["computed_hash"],
        actor_id=f"USR{current_user.id:03d}",
    )
    await log_audit(
        db,
        current_user.id,
        "INTEGRITY_VERIFIED",
        f"Verified {evidence.evidence_id}: valid={result['is_valid']}",
    )
    return result


@router.delete("/{evidence_id}")
async def delete_evidence(
    evidence_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("admin")),
):
    """Soft-delete an evidence record (Administrator only)."""
    evidence = await get_evidence(db, evidence_id)
    evidence.status = "deleted"
    await db.flush()
    await log_audit(
        db,
        current_user.id,
        "EVIDENCE_SOFT_DELETED",
        f"Marked {evidence.evidence_id} as deleted",
    )
    return {"message": f"Evidence {evidence.evidence_id} marked as deleted"}
