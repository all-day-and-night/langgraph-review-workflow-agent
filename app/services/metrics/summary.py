from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import transactional
from app.schemas.metrics import MetricsSummary
from app.services.metrics.citation_coverage import citation_coverage_rate
from app.services.metrics.decision_rates import decision_type_rates
from app.services.metrics.review_counts import count_reviews
from app.services.metrics.review_latency import review_latency_aggregates


async def get_metrics_summary(session: AsyncSession) -> MetricsSummary:
    """Compose dashboard metrics from separate aggregate queries."""
    total_reviews = await count_reviews(session=session)
    cite_rate = await citation_coverage_rate(session)
    avg_ms, p95_ms = await review_latency_aggregates(session)
    rates = await decision_type_rates(session)

    return MetricsSummary(
        total_reviews=total_reviews,
        avg_latency_ms=avg_ms,
        p95_latency_ms=p95_ms,
        citation_coverage_rate=cite_rate,
        approve_rate=rates.approve_rate,
        edit_rate=rates.edit_rate,
        reject_rate=rates.reject_rate,
    )


@transactional
async def fetch_metrics_summary(*, session: AsyncSession) -> MetricsSummary:
    """Load dashboard metrics using an application-managed DB session."""
    return await get_metrics_summary(session)
