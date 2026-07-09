from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from pgvector.sqlalchemy import Vector
from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.models.base import Base
from app.db.models.policy import EMBEDDING_DIM

if TYPE_CHECKING:
    from app.db.models.creative import Creative


class Review(Base):
    __tablename__ = "reviews"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    creative_id: Mapped[str] = mapped_column(
        String(255),
        ForeignKey("creatives.creative_id", ondelete="RESTRICT"),
        index=True,
    )
    creative_data: Mapped[dict] = mapped_column(JSONB)
    risk_flags: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    citations: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    suggested_fixes: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    risk_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    missing_disclosures: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    evidence_sufficiency: Mapped[str | None] = mapped_column(String(64), nullable=True)
    draft_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )

    creative: Mapped[Creative] = relationship(back_populates="reviews")
    decisions: Mapped[list[ReviewDecision]] = relationship(
        back_populates="review",
        cascade="all, delete-orphan",
    )


class ReviewDecision(Base):
    __tablename__ = "review_decisions"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    review_id: Mapped[int] = mapped_column(
        ForeignKey("reviews.id", ondelete="CASCADE"),
        index=True,
    )
    decision_type: Mapped[str] = mapped_column(String(32))
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    final_text: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    decided_by: Mapped[str | None] = mapped_column(String(255), nullable=True)
    decided_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )

    review: Mapped[Review] = relationship(back_populates="decisions")
    rejection_cases: Mapped[list[RejectionCase]] = relationship(
        back_populates="decision",
        cascade="all, delete-orphan",
    )


class RejectionCase(Base):
    __tablename__ = "rejection_cases"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    decision_id: Mapped[int] = mapped_column(
        ForeignKey("review_decisions.id", ondelete="CASCADE"),
        index=True,
    )
    violation_type: Mapped[str] = mapped_column(String(255))
    policy_refs: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    evidence_snippet: Mapped[str | None] = mapped_column(Text, nullable=True)
    suggested_fix: Mapped[str | None] = mapped_column(Text, nullable=True)
    embedding_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    embedding: Mapped[list[float]] = mapped_column(Vector(EMBEDDING_DIM))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )

    decision: Mapped[ReviewDecision] = relationship(back_populates="rejection_cases")
