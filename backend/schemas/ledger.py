"""Ledger / blockchain-style transaction Pydantic schemas."""

from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict


class LedgerTransactionResponse(BaseModel):
    block_number: int
    transaction_id: str
    evidence_id_str: Optional[str] = None
    case_id_str: Optional[str] = None
    operation: str
    evidence_hash: Optional[str] = None
    actor_id_str: Optional[str] = None
    timestamp: datetime
    previous_block_hash: Optional[str] = None
    current_block_hash: str

    model_config = ConfigDict(from_attributes=True)


class LedgerVerificationResponse(BaseModel):
    is_valid: bool
    total_blocks: int
    verified_blocks: int
    errors: List[str]
    verification_time_ms: float
