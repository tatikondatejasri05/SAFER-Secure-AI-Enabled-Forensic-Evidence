"""AI evidence classification API router for SAFER."""

from __future__ import annotations

import logging
from datetime import datetime
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from models.evidence import AIResult
from models.user import User
from routers.deps import check_case_access, get_current_active_user, log_audit
from schemas.evidence import AIResultResponse
from services.ai_classifier import CATEGORIES, MODEL_VERSION, classify_evidence
from services.custody import record_custody_event
from services.evidence import get_evidence
from services.semantic_search import get_search_engine

logger = logging.getLogger(__name__)

router = APIRouter()


class BatchClassifyRequest(BaseModel):
    evidence_ids: List[str]


@router.post("/classify/{evidence_id}", response_model=AIResultResponse)
async def classify_single_evidence(
    evidence_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Run AI classification on extracted text of an authorized evidence item."""
    evidence = await get_evidence(db, evidence_id)
    if current_user.role != "admin":
        await check_case_access(evidence.case_id, current_user, db)

    text = evidence.metadata_record.extracted_text if evidence.metadata_record else ""
    prediction = classify_evidence(text or evidence.filename)
    keywords_str = ", ".join(prediction.get("keywords", []))

    ai_record = AIResult(
        evidence_id=evidence.id,
        predicted_category=str(prediction["predicted_category"]),
        confidence=float(prediction["confidence"]),
        model_version=str(prediction["model_version"]),
        keywords=keywords_str,
        processed_at=datetime.utcnow(),
        human_review_status="pending",
    )
    db.add(ai_record)
    await db.flush()

    if text:
        try:
            get_search_engine().add_to_index(evidence.evidence_id, text)
        except Exception as exc:
            logger.warning("FAISS indexing skipped for %s: %s", evidence.evidence_id, exc)

    await record_custody_event(
        db=db,
        evidence_id=evidence.id,
        case_id=evidence.case_id,
        actor_id=current_user.id,
        action="ANALYSIS_PERFORMED",
        details=f"AI classified as '{ai_record.predicted_category}' (conf={ai_record.confidence})",
        evidence_hash=evidence.sha256_hash,
    )
    await log_audit(
        db,
        current_user.id,
        "AI_CLASSIFY",
        f"Classified {evidence.evidence_id} -> {ai_record.predicted_category}",
    )
    return AIResultResponse.model_validate(ai_record)


@router.get("/results/{evidence_id}", response_model=List[AIResultResponse])
async def get_ai_results(
    evidence_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Retrieve all AI classification results for an evidence item."""
    evidence = await get_evidence(db, evidence_id)
    if current_user.role not in {"admin", "auditor"}:
        await check_case_access(evidence.case_id, current_user, db)

    result = await db.execute(
        select(AIResult)
        .where(AIResult.evidence_id == evidence.id)
        .order_by(AIResult.processed_at.desc())
    )
    return [AIResultResponse.model_validate(r) for r in result.scalars().all()]


@router.post("/classify-batch", response_model=List[AIResultResponse])
async def classify_batch(
    payload: BatchClassifyRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Classify multiple evidence items in a single request."""
    results: List[AIResultResponse] = []
    for ev_id in payload.evidence_ids:
        res = await classify_single_evidence(ev_id, db=db, current_user=current_user)
        results.append(res)
    return results


@router.get("/model-info")
async def get_model_info(current_user: User = Depends(get_current_active_user)):
    """Return active AI classifier metadata and supported categories."""
    return {
        "model_version": MODEL_VERSION,
        "algorithm": "TF-IDF + Logistic Regression",
        "embedding_model": "all-MiniLM-L6-v2 (FAISS IndexFlatIP)",
        "categories": CATEGORIES,
    }
