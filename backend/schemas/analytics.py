"""Dashboard & reporting Pydantic schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List

from pydantic import BaseModel, ConfigDict

from schemas.case import CaseResponse


class DashboardMetrics(BaseModel):
    total_cases: int
    total_evidence: int
    encrypted_objects: int
    ai_classified: int
    integrity_checks_passed: int
    integrity_alerts: int
    avg_retrieval_latency_ms: float
    recent_custody_events: List[Dict[str, Any]]


class CaseReportResponse(BaseModel):
    case: CaseResponse
    evidence_list: List[Dict[str, Any]]
    ai_results: List[Dict[str, Any]]
    custody_chain: List[Dict[str, Any]]
    ledger_transactions: List[Dict[str, Any]]
    integrity_summary: Dict[str, Any]
    generated_at: datetime
