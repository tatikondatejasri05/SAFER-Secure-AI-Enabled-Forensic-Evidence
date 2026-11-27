"""LedgerTransaction ORM model – immutable blockchain-style audit ledger."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from database import Base


class LedgerTransaction(Base):
    __tablename__ = "ledger_transactions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    block_number: Mapped[int] = mapped_column(Integer, nullable=False)
    transaction_id: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    evidence_id_str: Mapped[str | None] = mapped_column(String(20), nullable=True)
    case_id_str: Mapped[str | None] = mapped_column(String(20), nullable=True)
    operation: Mapped[str] = mapped_column(String(50), nullable=False)
    evidence_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    actor_id_str: Mapped[str | None] = mapped_column(String(50), nullable=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    previous_block_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    current_block_hash: Mapped[str] = mapped_column(String(64), nullable=False)

    def __repr__(self) -> str:
        return (
            f"<LedgerTransaction block={self.block_number} "
            f"tx={self.transaction_id!r}>"
        )
