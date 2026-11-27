"""Chain-of-custody tracking API router for SAFER."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from models.case import Case
from models.user import User
from routers.deps import check_case_access, get_current_active_user, log_audit
from services.custody import get_custody_chain, record_custody_event
from services.evidence import get_evidence
from services.ledger import LedgerEmulator

router = APIRouter()


class CustodyTransferRequest(BaseModel):
    evidence_id: str
    to_user_id: int
    notes: Optional[str] = ""


@router.get("/{evidence_id}")
async def get_evidence_custody(
    evidence_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Retrieve the chronological chain of custody for an evidence item."""
    evidence = await get_evidence(db, evidence_id)
    if current_user.role not in {"admin", "auditor"}:
        await check_case_access(evidence.case_id, current_user, db)

    events = await get_custody_chain(db, evidence.id)
    return [
        {
            "id": e.id,
            "event_id": e.event_id,
            "evidence_id": e.evidence_id,
            "case_id": e.case_id,
            "actor_id": e.actor_id,
            "action": e.action,
            "details": e.details,
            "evidence_hash": e.evidence_hash,
            "timestamp": e.timestamp.isoformat(),
        }
        for e in events
    ]


@router.post("/transfer")
async def transfer_custody(
    payload: CustodyTransferRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Record a custody transfer of evidence to another investigator."""
    evidence = await get_evidence(db, payload.evidence_id)
    if current_user.role != "admin":
        await check_case_access(evidence.case_id, current_user, db)

    target_q = await db.execute(select(User).where(User.id == payload.to_user_id))
    target_user = target_q.scalars().first()
    if not target_user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Target user not found")

    details = (
        f"Transferred custody from {current_user.username} to {target_user.username}"
        + (f" ({payload.notes})" if payload.notes else "")
    )
    event = await record_custody_event(
        db=db,
        evidence_id=evidence.id,
        case_id=evidence.case_id,
        actor_id=current_user.id,
        action="EVIDENCE_TRANSFERRED",
        details=details,
        evidence_hash=evidence.sha256_hash,
    )

    case_q = await db.execute(select(Case).where(Case.id == evidence.case_id))
    case_obj = case_q.scalars().first()
    ledger = LedgerEmulator(db)
    await ledger.add_transaction(
        evidence_id=evidence.evidence_id,
        case_id=case_obj.case_id if case_obj else str(evidence.case_id),
        operation="CUSTODY_TRANSFER",
        evidence_hash=evidence.sha256_hash,
        actor_id=f"USR{current_user.id:03d}->USR{target_user.id:03d}",
    )
    await log_audit(db, current_user.id, "CUSTODY_TRANSFER", details)

    return {
        "event_id": event.event_id,
        "evidence_id": evidence.evidence_id,
        "action": event.action,
        "details": event.details,
        "timestamp": event.timestamp.isoformat(),
    }
