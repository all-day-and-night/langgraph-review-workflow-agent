from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import AsyncSessionLocal, transactional
from app.db.models.creative import Creative


def jsonl_record_to_creative_fields(rec: dict[str, Any]) -> dict[str, Any]:
    """Map one JSONL object to ORM column kwargs (excluding id / DB created_at)."""
    src = rec.get("created_at")
    source_date: date | None = None
    if isinstance(src, str) and src.strip():
        source_date = date.fromisoformat(src.strip())
    tags = rec.get("tags")
    if not isinstance(tags, list):
        tags = []
    disc = rec.get("disclaimer_text")
    if disc is None:
        disc = ""
    return {
        "source_created_at": source_date,
        "channel": rec.get("channel"),
        "product": rec.get("product"),
        "title": rec.get("title"),
        "body_text": rec.get("body_text"),
        "disclaimer_text": disc,
        "target": rec.get("target"),
        "tags": tags,
    }


def creative_row_to_payload(row: Creative) -> dict[str, Any]:
    """에이전트·도구가 기대하는 JSONL과 동일 키 형태로 조합한다."""
    raw_tags = row.tags
    if isinstance(raw_tags, list):
        tags: list[Any] = list(raw_tags)
    else:
        tags = []
    created_s = ""
    if row.source_created_at is not None:
        created_s = row.source_created_at.isoformat()
    return {
        "creative_id": row.creative_id,
        "created_at": created_s,
        "channel": row.channel or "",
        "product": row.product or "",
        "title": row.title or "",
        "body_text": row.body_text or "",
        "disclaimer_text": row.disclaimer_text if row.disclaimer_text is not None else "",
        "target": row.target or "",
        "tags": tags,
    }


async def get_creative_payload_by_id(creative_id: str) -> Any | None:
    """Load creative columns for ``creative_id`` as a JSON-shaped dict, or ``None``."""
    async with AsyncSessionLocal() as session:
        row = await session.scalar(
            select(Creative).where(Creative.creative_id == creative_id),
        )
    if row is None:
        return None
    return creative_row_to_payload(row)


@transactional
async def upsert_creative_records(
    records: list[dict[str, Any]],
    *,
    session: AsyncSession,
) -> int:
    """
    Upsert rows by ``creative_id`` (replace column fields when the row exists).
    Returns the number of records processed.
    """
    for rec in records:
        cid = rec["creative_id"]
        fields = jsonl_record_to_creative_fields(rec)
        existing = await session.scalar(
            select(Creative).where(Creative.creative_id == cid),
        )
        if existing is not None:
            for key, val in fields.items():
                setattr(existing, key, val)
        else:
            session.add(Creative(creative_id=cid, **fields))
    await session.commit()
    return len(records)


async def seed_creatives_from_jsonl(path: Path) -> int:
    """Load a JSONL file of creative records and upsert into ``creatives``."""
    if not path.is_file():
        raise FileNotFoundError(path)
    lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    records = [json.loads(line) for line in lines]
    return await upsert_creative_records(records)
