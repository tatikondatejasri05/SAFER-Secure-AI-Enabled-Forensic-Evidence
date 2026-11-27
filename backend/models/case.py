"""Case and CaseAssignment ORM models."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database import Base


class Case(Base):
    __tablename__ = "cases"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    case_id: Mapped[str] = mapped_column(String(20), unique=True, nullable=False, index=True)
    case_name: Mapped[str] = mapped_column(String(200), nullable=False)
    category: Mapped[str | None] = mapped_column(String(100), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="open")
    created_by: Mapped[int | None] = mapped_column(Integer, ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    # ── Relationships ──────────────────────────────────────────────────
    assignments = relationship("CaseAssignment", back_populates="case", lazy="selectin")
    evidence_items = relationship("Evidence", back_populates="case", lazy="selectin")
    custody_logs = relationship("CustodyLog", back_populates="case", lazy="selectin")

    def __repr__(self) -> str:
        return f"<Case id={self.id} case_id={self.case_id!r} status={self.status!r}>"


class CaseAssignment(Base):
    __tablename__ = "case_assignments"
    __table_args__ = (
        UniqueConstraint("case_id", "user_id", name="uq_case_user"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    case_id: Mapped[int] = mapped_column(Integer, ForeignKey("cases.id"), nullable=False)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    permission: Mapped[str] = mapped_column(String(20), default="read")
    assigned_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    # ── Relationships ──────────────────────────────────────────────────
    case = relationship("Case", back_populates="assignments")
    user = relationship("User", back_populates="case_assignments")

    def __repr__(self) -> str:
        return f"<CaseAssignment case_id={self.case_id} user_id={self.user_id}>"
