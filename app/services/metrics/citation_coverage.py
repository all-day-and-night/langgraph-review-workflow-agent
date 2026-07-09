from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy import and_, case, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.review import Review


def _review_has_citations_expr():
    return and_(
        Review.citations.isnot(None),
        sa.func.coalesce(sa.func.jsonb_array_length(Review.citations), 0) > 0,
    )


async def citation_coverage_rate(session: AsyncSession) -> float | None:
    """
    Share of reviews that have at least one citation in ``reviews.citations``.
    ``None`` when there are no reviews.
    """
    has_cite = _review_has_citations_expr()
    row = await session.execute(
        select(
            sa.func.count(Review.id),
            sa.func.coalesce(
                sa.func.sum(case((has_cite, 1), else_=0)),
                0,
            ),
        ),
    )
    total, with_cite = row.one()
    if total == 0:
        return None
    return float(with_cite) / float(total)
