"""Chain-of-custody logging service for SAFER."""

from __future__ import annotations

import logging
import uuid
from datetime import datetime
from typing import List

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.audit import CustodyLog

logger = logging.getLogger(__name__)

VALID_CUSTODY_ACTIONS = {
    "EVIDENCE_ACQUIRED",
    "EVIDENCE_REGISTERED",
    "EVIDENCE_ACCESSED",
    "EVIDENCE_TRANSFERRED",
    "WORKING_COPY_CREATED",
    "ANALYSIS_PERFORMED",
    "INTEGRITY_VERIFIED",
    "EVIDENCE_EXPORTED",
}


async def record_custody_event(
    db: AsyncSession,
    evidence_id: int,
    case_id: int,
    actor_id: int,
    action: str,
    details: str = "",
    evidence_hash: str = "",
) -> CustodyLog:
    """Append a new immutable chain-of-custody event to the database."""
    event_id = f"CUS-{uuid.uuid4().hex[:10].upper()}"
    entry = CustodyLog(
        event_id=event_id,
        evidence_id=evidence_id,
        case_id=case_id,
        actor_id=actor_id,
        action=action,
        details=details,
        evidence_hash=evidence_hash,
        timestamp=datetime.utcnow(),
    )
    db.add(entry)
    await db.flush()
    logger.info(
        "Custody event recorded: %s | action=%s evidence_id=%s actor=%s",
        event_id,
        action,
        evidence_id,
        actor_id,
    )
    return entry


async def get_custody_chain(db: AsyncSession, evidence_id: int) -> List[CustodyLog]:
    """Return all custody events for an evidence item ordered chronologically."""
    result = await db.execute(
        select(CustodyLog)
        .where(CustodyLog.evidence_id == evidence_id)
        .order_by(CustodyLog.timestamp.asc(), CustodyLog.id.asc())
    )
    return list(result.scalars().all())


async def get_case_custody_events(db: AsyncSession, case_id: int) -> List[CustodyLog]:
    """Return all custody events associated with a case ordered chronologically."""
    result = await db.execute(
        select(CustodyLog)
        .where(CustodyLog.case_id == case_id)
        .order_by(CustodyLog.timestamp.asc(), CustodyLog.id.asc())
    )
    return list(result.scalars().all())
