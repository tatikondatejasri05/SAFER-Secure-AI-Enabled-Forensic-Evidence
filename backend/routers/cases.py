"""Case management API router for SAFER."""

from __future__ import annotations

import logging
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from models.case import Case, CaseAssignment
from models.user import User
from routers.deps import check_case_access, get_current_active_user, log_audit, require_role
from schemas.case import (
    CaseAssignmentCreate,
    CaseAssignmentResponse,
    CaseCreate,
    CaseResponse,
    CaseUpdate,
)
from schemas.evidence import EvidenceResponse
from services.evidence import get_case_evidence

logger = logging.getLogger(__name__)

router = APIRouter()


async def _resolve_case(db: AsyncSession, case_identifier: str) -> Case:
    """Resolve a case by string case_id (CASE001) or numeric primary key."""
    if case_identifier.isdigit():
        stmt = select(Case).where(
            (Case.id == int(case_identifier)) | (Case.case_id == case_identifier)
        )
    else:
        stmt = select(Case).where(Case.case_id == case_identifier)
    result = await db.execute(stmt)
    case_obj = result.scalars().first()
    if not case_obj:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Case not found")
    return case_obj


@router.post("/", response_model=CaseResponse, status_code=status.HTTP_201_CREATED)
async def create_case(
    payload: CaseCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("admin", "lead_investigator")),
):
    """Create a new investigation case and assign the creator."""
    count_q = await db.execute(select(func.count(Case.id)))
    next_num = (count_q.scalar() or 0) + 1
    case_id_str = f"CASE{next_num:03d}"

    new_case = Case(
        case_id=case_id_str,
        case_name=payload.case_name,
        category=payload.category,
        description=payload.description,
        status="open",
        created_by=current_user.id,
    )
    db.add(new_case)
    await db.flush()

    assignment = CaseAssignment(
        case_id=new_case.id,
        user_id=current_user.id,
        permission="admin",
    )
    db.add(assignment)
    await db.flush()

    await log_audit(
        db,
        current_user.id,
        "CASE_CREATED",
        f"Created case {case_id_str}: {payload.case_name}",
    )
    return CaseResponse.model_validate(new_case)


@router.get("/", response_model=List[CaseResponse])
async def list_cases(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """List cases authorized for the current user (admins see all)."""
    if current_user.role in {"admin", "auditor"}:
        result = await db.execute(select(Case).order_by(Case.id.asc()))
    else:
        result = await db.execute(
            select(Case)
            .join(CaseAssignment, CaseAssignment.case_id == Case.id)
            .where(CaseAssignment.user_id == current_user.id)
            .order_by(Case.id.asc())
        )
    return [CaseResponse.model_validate(c) for c in result.scalars().all()]


@router.get("/{case_id}", response_model=CaseResponse)
async def get_case(
    case_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Retrieve details for an authorized case."""
    case_obj = await _resolve_case(db, case_id)
    if current_user.role not in {"admin", "auditor"}:
        await check_case_access(case_obj.id, current_user, db)
    return CaseResponse.model_validate(case_obj)


@router.put("/{case_id}", response_model=CaseResponse)
async def update_case(
    case_id: str,
    payload: CaseUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("admin", "lead_investigator")),
):
    """Update case metadata or status."""
    case_obj = await _resolve_case(db, case_id)
    if current_user.role != "admin":
        await check_case_access(case_obj.id, current_user, db)

    if payload.case_name is not None:
        case_obj.case_name = payload.case_name
    if payload.category is not None:
        case_obj.category = payload.category
    if payload.description is not None:
        case_obj.description = payload.description
    if payload.status is not None:
        case_obj.status = payload.status

    await db.flush()
    await log_audit(db, current_user.id, "CASE_UPDATED", f"Updated case {case_obj.case_id}")
    return CaseResponse.model_validate(case_obj)


@router.post("/{case_id}/assign", response_model=CaseAssignmentResponse)
async def assign_investigator(
    case_id: str,
    payload: CaseAssignmentCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("admin", "lead_investigator")),
):
    """Assign an investigator to a case with read/write/admin permission."""
    case_obj = await _resolve_case(db, case_id)
    if current_user.role != "admin":
        await check_case_access(case_obj.id, current_user, db)

    existing_q = await db.execute(
        select(CaseAssignment).where(
            CaseAssignment.case_id == case_obj.id,
            CaseAssignment.user_id == payload.user_id,
        )
    )
    existing = existing_q.scalars().first()
    if existing:
        existing.permission = payload.permission
        await db.flush()
        assignment = existing
    else:
        assignment = CaseAssignment(
            case_id=case_obj.id,
            user_id=payload.user_id,
            permission=payload.permission,
        )
        db.add(assignment)
        await db.flush()

    await log_audit(
        db,
        current_user.id,
        "CASE_ASSIGNED",
        f"Assigned user {payload.user_id} to {case_obj.case_id} ({payload.permission})",
    )
    return CaseAssignmentResponse.model_validate(assignment)


@router.get("/{case_id}/assignments", response_model=List[CaseAssignmentResponse])
async def list_case_assignments(
    case_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """List investigator assignments for a case."""
    case_obj = await _resolve_case(db, case_id)
    if current_user.role not in {"admin", "auditor"}:
        await check_case_access(case_obj.id, current_user, db)
    result = await db.execute(
        select(CaseAssignment).where(CaseAssignment.case_id == case_obj.id)
    )
    return [CaseAssignmentResponse.model_validate(a) for a in result.scalars().all()]


@router.get("/{case_id}/evidence", response_model=List[EvidenceResponse])
async def list_case_evidence(
    case_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """List all evidence associated with an authorized case."""
    case_obj = await _resolve_case(db, case_id)
    if current_user.role not in {"admin", "auditor"}:
        await check_case_access(case_obj.id, current_user, db)
    items = await get_case_evidence(db, case_obj.id)
    return [EvidenceResponse.model_validate(e) for e in items]
