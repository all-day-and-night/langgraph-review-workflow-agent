from __future__ import annotations

from dataclasses import dataclass

import sqlalchemy as sa
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.review import ReviewDecision


@dataclass(frozen=True)
class DecisionRates:
    approve_rate: float | None
    edit_rate: float | None
    reject_rate: float | None


async def decision_type_rates(session: AsyncSession) -> DecisionRates:
    """Approve / edit / reject shares over all ``review_decisions`` rows."""
    rows = (
        await session.execute(
            select(ReviewDecision.decision_type, sa.func.count()).group_by(
                ReviewDecision.decision_type,
            ),
        )
    ).all()
    if not rows:
        return DecisionRates(approve_rate=None, edit_rate=None, reject_rate=None)

    total = sum(c for _, c in rows)
    if total == 0:
        return DecisionRates(approve_rate=None, edit_rate=None, reject_rate=None)

    approve = next((c for t, c in rows if t == "approve"), 0)
    edit = next((c for t, c in rows if t == "edit"), 0)
    reject = next((c for t, c in rows if t == "reject"), 0)

    return DecisionRates(
        approve_rate=float(approve) / total,
        edit_rate=float(edit) / total,
        reject_rate=float(reject) / total,
    )
