from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import transactional
from app.db.models.review import Review


@transactional
async def count_reviews(*, session: AsyncSession) -> int:
    """Return the number of rows in ``reviews``."""
    n = await session.scalar(select(func.count(Review.id)))
    return int(n or 0)
