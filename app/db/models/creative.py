from __future__ import annotations

from datetime import date, datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import Date, DateTime, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.models.base import Base

if TYPE_CHECKING:
    from app.db.models.review import Review


class Creative(Base):
    """광고 소재. JSONL과 동일 필드를 컬럼으로 보관한다."""

    __tablename__ = "creatives"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    creative_id: Mapped[str] = mapped_column(String(255), unique=True, index=True)

    # JSON `created_at` (소재 기준일) — DB 행 생성시각은 아래 `created_at`
    source_created_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    channel: Mapped[str | None] = mapped_column(String(128), nullable=True)
    product: Mapped[str | None] = mapped_column(String(255), nullable=True)
    title: Mapped[str | None] = mapped_column(Text, nullable=True)
    body_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    disclaimer_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    target: Mapped[str | None] = mapped_column(String(128), nullable=True)
    tags: Mapped[list[Any] | None] = mapped_column(JSONB, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )

    reviews: Mapped[list[Review]] = relationship(back_populates="creative")
