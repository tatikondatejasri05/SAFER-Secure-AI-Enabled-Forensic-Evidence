"""Case & CaseAssignment Pydantic schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


# ── Request schemas ────────────────────────────────────────────────────

class CaseCreate(BaseModel):
    case_name: str
    category: str
    description: Optional[str] = None


class CaseUpdate(BaseModel):
    case_name: Optional[str] = None
    category: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None


class CaseAssignmentCreate(BaseModel):
    user_id: int
    permission: str = "read"


# ── Response schemas ───────────────────────────────────────────────────

class CaseResponse(BaseModel):
    id: int
    case_id: str
    case_name: str
    category: Optional[str] = None
    description: Optional[str] = None
    status: str
    created_by: Optional[int] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CaseAssignmentResponse(BaseModel):
    id: int
    case_id: int
    user_id: int
    permission: str
    assigned_at: datetime

    model_config = ConfigDict(from_attributes=True)
