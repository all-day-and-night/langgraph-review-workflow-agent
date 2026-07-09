from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.review import Review


async def review_latency_aggregates(
    session: AsyncSession,
) -> tuple[float | None, float | None]:
    """
    Average and p95 of ``reviews.latency_ms`` over rows where it is set.
    Returns ``(None, None)`` when there is no such row.
    """
    row = await session.execute(
        select(
            sa.func.avg(Review.latency_ms),
            sa.func.percentile_cont(0.95).within_group(Review.latency_ms),
        ).where(Review.latency_ms.isnot(None)),
    )
    avg_lat, p95_lat = row.one()
    avg_ms = float(avg_lat) if avg_lat is not None else None
    p95_ms = float(p95_lat) if p95_lat is not None else None
    return avg_ms, p95_ms
