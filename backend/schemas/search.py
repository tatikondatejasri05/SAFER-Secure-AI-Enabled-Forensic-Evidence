"""Semantic & keyword search Pydantic schemas."""

from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict


class SemanticSearchRequest(BaseModel):
    query: str
    case_id: Optional[str] = None
    top_k: int = 10
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None


class SearchResult(BaseModel):
    evidence_id: str
    case_id: str
    filename: str
    category: Optional[str] = None
    similarity_score: float
    acquisition_time: datetime
    integrity_verified: bool

    model_config = ConfigDict(from_attributes=True)


class SemanticSearchResponse(BaseModel):
    query: str
    results: List[SearchResult]
    total_results: int
    search_time_ms: float


class KeywordSearchRequest(BaseModel):
    keyword: str
    case_id: Optional[str] = None
    file_type: Optional[str] = None
