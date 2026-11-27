"""Hash-linked append-only ledger emulator for SAFER.

NOTE: This module implements a local PostgreSQL-backed, SHA-256 hash-linked
ledger emulator for research simulation. It is NOT a distributed production
blockchain (e.g., Hyperledger Fabric).
"""

from __future__ import annotations

import hashlib
import json
import logging
import time
from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from models.ledger import LedgerTransaction

logger = logging.getLogger(__name__)

GENESIS_HASH = "0" * 64


class LedgerEmulator:
    """Append-only, hash-linked ledger emulator for tamper-evident custody."""

    def __init__(self, db_session: AsyncSession) -> None:
        self.db = db_session

    @staticmethod
    def _compute_block_hash(block_data: Dict[str, Any]) -> str:
        """Compute deterministic SHA-256 hash over canonical JSON of block contents."""
        canonical = json.dumps(block_data, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    async def add_transaction(
        self,
        evidence_id: str,
        case_id: str,
        operation: str,
        evidence_hash: str,
        actor_id: str,
    ) -> Dict[str, Any]:
        """Append a new hash-linked transaction block to the ledger."""
        result = await self.db.execute(
            select(LedgerTransaction).order_by(LedgerTransaction.block_number.desc()).limit(1)
        )
        last_tx = result.scalars().first()

        block_number = 1 if last_tx is None else last_tx.block_number + 1
        previous_hash = GENESIS_HASH if last_tx is None else last_tx.current_block_hash
        transaction_id = f"TXN{block_number:04d}"
        ts = datetime.utcnow().replace(microsecond=0)

        payload = {
            "block_number": block_number,
            "transaction_id": transaction_id,
            "evidence_id_str": evidence_id,
            "case_id_str": case_id,
            "operation": operation,
            "evidence_hash": evidence_hash,
            "actor_id_str": actor_id,
            "timestamp": ts.isoformat(),
            "previous_block_hash": previous_hash,
        }
        current_hash = self._compute_block_hash(payload)

        tx = LedgerTransaction(
            block_number=block_number,
            transaction_id=transaction_id,
            evidence_id_str=evidence_id,
            case_id_str=case_id,
            operation=operation,
            evidence_hash=evidence_hash,
            actor_id_str=actor_id,
            timestamp=ts,
            previous_block_hash=previous_hash,
            current_block_hash=current_hash,
        )
        self.db.add(tx)
        await self.db.flush()

        logger.info(
            "Ledger block #%d (%s) added for %s [%s]",
            block_number,
            transaction_id,
            evidence_id,
            operation,
        )
        return {**payload, "current_block_hash": current_hash}

    async def verify_chain(self) -> Dict[str, Any]:
        """Verify hash integrity and previous-hash linkage across all ledger blocks."""
        start = time.perf_counter()
        result = await self.db.execute(
            select(LedgerTransaction).order_by(LedgerTransaction.block_number.asc())
        )
        blocks = list(result.scalars().all())
        errors: List[str] = []
        verified_count = 0
        expected_prev = GENESIS_HASH

        for idx, block in enumerate(blocks, start=1):
            if block.block_number != idx:
                errors.append(
                    f"Block sequence mismatch: expected #{idx}, found #{block.block_number}"
                )

            if block.previous_block_hash != expected_prev:
                errors.append(
                    f"Block #{block.block_number} ({block.transaction_id}) previous_block_hash mismatch"
                )

            payload = {
                "block_number": block.block_number,
                "transaction_id": block.transaction_id,
                "evidence_id_str": block.evidence_id_str,
                "case_id_str": block.case_id_str,
                "operation": block.operation,
                "evidence_hash": block.evidence_hash,
                "actor_id_str": block.actor_id_str,
                "timestamp": block.timestamp.replace(microsecond=0).isoformat(),
                "previous_block_hash": block.previous_block_hash,
            }
            recomputed = self._compute_block_hash(payload)
            if recomputed != block.current_block_hash:
                errors.append(
                    f"Block #{block.block_number} ({block.transaction_id}) hash tampered"
                )
            else:
                verified_count += 1

            expected_prev = block.current_block_hash

        elapsed_ms = (time.perf_counter() - start) * 1000.0
        return {
            "is_valid": len(errors) == 0,
            "total_blocks": len(blocks),
            "verified_blocks": verified_count,
            "errors": errors,
            "verification_time_ms": round(elapsed_ms, 3),
        }

    async def get_transactions(
        self,
        evidence_id: Optional[str] = None,
        case_id: Optional[str] = None,
        skip: int = 0,
        limit: int = 100,
    ) -> List[LedgerTransaction]:
        """Query ledger transactions with optional evidence/case filters."""
        stmt = select(LedgerTransaction)
        if evidence_id:
            stmt = stmt.where(LedgerTransaction.evidence_id_str == evidence_id)
        if case_id:
            stmt = stmt.where(LedgerTransaction.case_id_str == case_id)
        stmt = stmt.order_by(LedgerTransaction.block_number.desc()).offset(skip).limit(limit)
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_transaction(self, transaction_id: str) -> Optional[LedgerTransaction]:
        """Fetch a single ledger transaction by transaction_id."""
        result = await self.db.execute(
            select(LedgerTransaction).where(LedgerTransaction.transaction_id == transaction_id)
        )
        return result.scalars().first()

    async def get_stats(self) -> Dict[str, Any]:
        """Return summary statistics for the ledger emulator."""
        total_q = await self.db.execute(select(func.count(LedgerTransaction.id)))
        total_blocks = total_q.scalar() or 0
        latest_q = await self.db.execute(
            select(LedgerTransaction).order_by(LedgerTransaction.block_number.desc()).limit(1)
        )
        latest = latest_q.scalars().first()
        return {
            "total_blocks": total_blocks,
            "latest_block_number": latest.block_number if latest else 0,
            "latest_block_hash": latest.current_block_hash if latest else GENESIS_HASH,
            "latest_timestamp": latest.timestamp.isoformat() if latest else None,
            "emulator_notice": "Local hash-linked ledger emulator (non-distributed)",
        }
