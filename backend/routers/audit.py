"""Audit log API router for SAFER (Administrator & Auditor access)."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from models.audit import AuditLog
from models.user import User
from routers.deps import require_role

router = APIRouter()


@router.get("/logs")
async def list_audit_logs(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    actor_id: Optional[int] = Query(None),
    activity: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("admin", "auditor")),
):
    """List system audit logs with pagination and optional filters."""
    stmt = select(AuditLog)
    if actor_id is not None:
        stmt = stmt.where(AuditLog.actor_id == actor_id)
    if activity:
        stmt = stmt.where(AuditLog.activity.ilike(f"%{activity}%"))
    stmt = stmt.order_by(AuditLog.timestamp.desc(), AuditLog.id.desc()).offset(skip).limit(limit)
    rows = (await db.execute(stmt)).scalars().all()
    return [
        {
            "id": log.id,
            "event_id": log.event_id,
            "actor_id": log.actor_id,
            "activity": log.activity,
            "details": log.details or "",
            "ip_address": log.ip_address or "",
            "timestamp": log.timestamp.isoformat(),
        }
        for log in rows
    ]


@router.get("/logs/{event_id}")
async def get_audit_log(
    event_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("admin", "auditor")),
):
    """Retrieve a single audit log entry by event_id."""
    row = (
        await db.execute(select(AuditLog).where(AuditLog.event_id == event_id))
    ).scalars().first()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Audit log not found")
    return {
        "id": row.id,
        "event_id": row.event_id,
        "actor_id": row.actor_id,
        "activity": row.activity,
        "details": row.details or "",
        "ip_address": row.ip_address or "",
        "timestamp": row.timestamp.isoformat(),
    }
