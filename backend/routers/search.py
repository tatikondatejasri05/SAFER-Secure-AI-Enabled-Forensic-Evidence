"""Semantic and keyword evidence search API router for SAFER."""

from __future__ import annotations

import logging
import time
import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from models.audit import RetrievalLog
from models.case import Case, CaseAssignment
from models.evidence import Evidence, EvidenceMetadata
from models.user import User
from routers.deps import get_current_active_user, log_audit
from schemas.search import SearchResult, SemanticSearchRequest, SemanticSearchResponse
from services.semantic_search import get_search_engine

logger = logging.getLogger(__name__)

router = APIRouter()


async def _authorized_case_ids(user: User, db: AsyncSession) -> Optional[set[int]]:
    """Return set of authorized numeric case IDs, or None if user has global read access."""
    if user.role in {"admin", "auditor"}:
        return None
    result = await db.execute(
        select(CaseAssignment.case_id).where(CaseAssignment.user_id == user.id)
    )
    return set(result.scalars().all())


@router.post("/semantic", response_model=SemanticSearchResponse)
async def semantic_search_endpoint(
    payload: SemanticSearchRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Perform natural-language semantic similarity search filtered by case permissions."""
    start = time.perf_counter()
    allowed_cases = await _authorized_case_ids(current_user, db)

    engine = get_search_engine()
    raw_hits = engine.search(payload.query, top_k=max(payload.top_k * 3, 30))

    results: List[SearchResult] = []
    for hit in raw_hits:
        ev_id_str = str(hit["evidence_id"])
        ev_q = await db.execute(select(Evidence).where(Evidence.evidence_id == ev_id_str))
        ev = ev_q.scalars().first()
        if not ev or ev.status == "deleted":
            continue
        if allowed_cases is not None and ev.case_id not in allowed_cases:
            continue

        case_q = await db.execute(select(Case).where(Case.id == ev.case_id))
        case_obj = case_q.scalars().first()
        case_str = case_obj.case_id if case_obj else str(ev.case_id)

        if payload.case_id and case_str != payload.case_id:
            continue
        if payload.date_from and ev.acquisition_time < payload.date_from:
            continue
        if payload.date_to and ev.acquisition_time > payload.date_to:
            continue

        latest_ai = ev.ai_results[-1] if ev.ai_results else None
        results.append(
            SearchResult(
                evidence_id=ev.evidence_id,
                case_id=case_str,
                filename=ev.filename,
                category=latest_ai.predicted_category if latest_ai else None,
                similarity_score=float(hit["similarity_score"]),
                acquisition_time=ev.acquisition_time,
                integrity_verified=bool(ev.sha256_hash),
            )
        )
        if len(results) >= payload.top_k:
            break

    elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)

    retrieval_log = RetrievalLog(
        query_id=f"QRY-{uuid.uuid4().hex[:8].upper()}",
        actor_id=current_user.id,
        query_text=payload.query,
        results_count=len(results),
    )
    db.add(retrieval_log)
    await db.flush()
    await log_audit(
        db,
        current_user.id,
        "SEMANTIC_SEARCH",
        f"Query='{payload.query[:80]}' returned {len(results)} results in {elapsed_ms} ms",
    )

    return SemanticSearchResponse(
        query=payload.query,
        results=results,
        total_results=len(results),
        search_time_ms=elapsed_ms,
    )


@router.get("/keyword", response_model=List[SearchResult])
async def keyword_search_endpoint(
    keyword: str = Query(..., min_length=1),
    case_id: Optional[str] = Query(None),
    file_type: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Baseline keyword search across extracted evidence text and filenames."""
    allowed_cases = await _authorized_case_ids(current_user, db)

    stmt = (
        select(Evidence, Case)
        .join(Case, Case.id == Evidence.case_id)
        .outerjoin(EvidenceMetadata, EvidenceMetadata.evidence_id == Evidence.id)
        .where(
            Evidence.status != "deleted",
            (Evidence.filename.ilike(f"%{keyword}%"))
            | (EvidenceMetadata.extracted_text.ilike(f"%{keyword}%")),
        )
    )
    if case_id:
        stmt = stmt.where(Case.case_id == case_id)
    if file_type:
        stmt = stmt.where(Evidence.file_type == file_type)

    rows = (await db.execute(stmt)).all()
    results: List[SearchResult] = []
    for ev, case_obj in rows:
        if allowed_cases is not None and ev.case_id not in allowed_cases:
            continue
        latest_ai = ev.ai_results[-1] if ev.ai_results else None
        results.append(
            SearchResult(
                evidence_id=ev.evidence_id,
                case_id=case_obj.case_id,
                filename=ev.filename,
                category=latest_ai.predicted_category if latest_ai else None,
                similarity_score=1.0,
                acquisition_time=ev.acquisition_time,
                integrity_verified=bool(ev.sha256_hash),
            )
        )
    return results
