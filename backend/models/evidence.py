"""Evidence, EvidenceMetadata, and AIResult ORM models."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database import Base


class Evidence(Base):
    __tablename__ = "evidence"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    evidence_id: Mapped[str] = mapped_column(String(20), unique=True, nullable=False, index=True)
    case_id: Mapped[int] = mapped_column(Integer, ForeignKey("cases.id"), nullable=False)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    original_filename: Mapped[str | None] = mapped_column(String(255), nullable=True)
    file_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    file_size: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    sha256_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    encrypted_object_key: Mapped[str | None] = mapped_column(String(500), nullable=True)
    uploaded_by: Mapped[int | None] = mapped_column(Integer, ForeignKey("users.id"), nullable=True)
    acquisition_time: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    source_info: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="acquired")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    # ── Relationships ──────────────────────────────────────────────────
    case = relationship("Case", back_populates="evidence_items")
    metadata_record = relationship(
        "EvidenceMetadata", back_populates="evidence", uselist=False, lazy="selectin"
    )
    ai_results = relationship("AIResult", back_populates="evidence", lazy="selectin")
    custody_logs = relationship("CustodyLog", back_populates="evidence", lazy="selectin")

    def __repr__(self) -> str:
        return f"<Evidence id={self.id} evidence_id={self.evidence_id!r}>"


class EvidenceMetadata(Base):
    __tablename__ = "evidence_metadata"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    evidence_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("evidence.id"), unique=True, nullable=False
    )
    extracted_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    metadata_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    keywords: Mapped[str | None] = mapped_column(Text, nullable=True)
    processing_status: Mapped[str] = mapped_column(String(20), default="pending")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    # ── Relationships ──────────────────────────────────────────────────
    evidence = relationship("Evidence", back_populates="metadata_record")

    def __repr__(self) -> str:
        return f"<EvidenceMetadata evidence_id={self.evidence_id}>"


class AIResult(Base):
    __tablename__ = "ai_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    evidence_id: Mapped[int] = mapped_column(Integer, ForeignKey("evidence.id"), nullable=False)
    predicted_category: Mapped[str | None] = mapped_column(String(100), nullable=True)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    model_version: Mapped[str | None] = mapped_column(String(50), nullable=True)
    keywords: Mapped[str | None] = mapped_column(Text, nullable=True)
    processed_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    human_review_status: Mapped[str] = mapped_column(String(20), default="pending")

    # ── Relationships ──────────────────────────────────────────────────
    evidence = relationship("Evidence", back_populates="ai_results")

    def __repr__(self) -> str:
        return f"<AIResult id={self.id} evidence_id={self.evidence_id}>"
