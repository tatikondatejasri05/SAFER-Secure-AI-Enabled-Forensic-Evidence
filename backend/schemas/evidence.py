"""Evidence, EvidenceMetadata, and AIResult Pydantic schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any, List, Optional

from pydantic import BaseModel, ConfigDict


class EvidenceResponse(BaseModel):
    id: int
    evidence_id: str
    case_id: int
    filename: str
    original_filename: Optional[str] = None
    file_type: Optional[str] = None
    file_size: Optional[int] = None
    sha256_hash: str
    uploaded_by: Optional[int] = None
    acquisition_time: datetime
    source_info: Optional[str] = None
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class EvidenceMetadataResponse(BaseModel):
    id: int
    evidence_id: int
    extracted_text: Optional[str] = None
    metadata_json: Optional[dict[str, Any]] = None
    keywords: Optional[str] = None
    processing_status: str

    model_config = ConfigDict(from_attributes=True)


class AIResultResponse(BaseModel):
    id: int
    evidence_id: int
    predicted_category: Optional[str] = None
    confidence: Optional[float] = None
    model_version: Optional[str] = None
    keywords: Optional[str] = None
    processed_at: datetime
    human_review_status: str

    model_config = ConfigDict(from_attributes=True)


class EvidenceDetailResponse(BaseModel):
    evidence: EvidenceResponse
    metadata: Optional[EvidenceMetadataResponse] = None
    ai_result: Optional[AIResultResponse] = None
    custody_events: List[dict[str, Any]] = []

    model_config = ConfigDict(from_attributes=True)
