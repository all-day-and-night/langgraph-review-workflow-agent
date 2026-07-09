from __future__ import annotations

from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import transactional
from app.db.models.review import RejectionCase, Review, ReviewDecision
from app.schemas.history import (
    DecisionDetail,
    RejectionCaseItem,
    RejectionCaseListResponse,
    RejectionCaseSummary,
    ReviewDecisionItem,
    ReviewDecisionListResponse,
    ReviewDetailResponse,
)


@transactional
async def list_review_decisions(
    *,
    session: AsyncSession,
    decision_type: str | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    limit: int = 100,
    offset: int = 0,
) -> ReviewDecisionListResponse:
    """Return paginated review decisions joined with creative_id from reviews."""
    base_stmt = (
        select(ReviewDecision, Review.creative_id)
        .join(Review, ReviewDecision.review_id == Review.id)
    )
    if decision_type:
        base_stmt = base_stmt.where(ReviewDecision.decision_type == decision_type)
    if date_from:
        base_stmt = base_stmt.where(ReviewDecision.decided_at >= date_from)
    if date_to:
        base_stmt = base_stmt.where(ReviewDecision.decided_at <= date_to)

    count_stmt = select(func.count()).select_from(base_stmt.subquery())
    total: int = (await session.execute(count_stmt)).scalar_one()

    rows_stmt = base_stmt.order_by(ReviewDecision.decided_at.desc()).limit(limit).offset(offset)
    rows = (await session.execute(rows_stmt)).all()

    items = [
        ReviewDecisionItem(
            id=rd.id,
            review_id=rd.review_id,
            creative_id=creative_id,
            decision_type=rd.decision_type,
            reason=rd.reason,
            decided_by=rd.decided_by,
            decided_at=rd.decided_at,
        )
        for rd, creative_id in rows
    ]
    return ReviewDecisionListResponse(items=items, total=total)


@transactional
async def get_review_detail(
    review_id: int,
    *,
    session: AsyncSession,
) -> ReviewDetailResponse | None:
    """Return full review details including decisions and rejection cases."""
    review = await session.get(Review, review_id)
    if review is None:
        return None

    decision_stmt = select(ReviewDecision).where(ReviewDecision.review_id == review_id)
    decisions = list((await session.execute(decision_stmt)).scalars().all())

    reject_decision_ids = [d.id for d in decisions if d.decision_type == "reject"]
    rejection_cases_by_decision: dict[int, list[RejectionCase]] = {
        d_id: [] for d_id in reject_decision_ids
    }
    if reject_decision_ids:
        rc_stmt = select(RejectionCase).where(
            RejectionCase.decision_id.in_(reject_decision_ids)
        )
        for rc in (await session.execute(rc_stmt)).scalars().all():
            rejection_cases_by_decision[rc.decision_id].append(rc)

    decision_details = [
        DecisionDetail(
            id=d.id,
            decision_type=d.decision_type,
            reason=d.reason,
            final_text=d.final_text,
            decided_by=d.decided_by,
            decided_at=d.decided_at,
            rejection_cases=[
                RejectionCaseSummary(
                    id=rc.id,
                    violation_type=rc.violation_type,
                    policy_refs=rc.policy_refs,
                    evidence_snippet=rc.evidence_snippet,
                    suggested_fix=rc.suggested_fix,
                    created_at=rc.created_at,
                )
                for rc in rejection_cases_by_decision.get(d.id, [])
            ],
        )
        for d in decisions
    ]

    return ReviewDetailResponse(
        review_id=review.id,
        creative_id=review.creative_id,
        creative_data=review.creative_data,
        risk_flags=review.risk_flags,
        citations=review.citations,
        suggested_fixes=review.suggested_fixes,
        risk_score=review.risk_score,
        missing_disclosures=review.missing_disclosures,
        evidence_sufficiency=review.evidence_sufficiency,
        draft_summary=review.draft_summary,
        decisions=decision_details,
    )


@transactional
async def list_rejection_cases(
    *,
    session: AsyncSession,
    limit: int = 100,
    offset: int = 0,
) -> RejectionCaseListResponse:
    """Return paginated rejection cases ordered by created_at DESC."""
    count_stmt = select(func.count()).select_from(RejectionCase)
    total: int = (await session.execute(count_stmt)).scalar_one()

    rows_stmt = (
        select(RejectionCase)
        .order_by(RejectionCase.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    cases = list((await session.execute(rows_stmt)).scalars().all())

    items = [
        RejectionCaseItem(
            id=rc.id,
            decision_id=rc.decision_id,
            violation_type=rc.violation_type,
            policy_refs=rc.policy_refs,
            evidence_snippet=rc.evidence_snippet,
            suggested_fix=rc.suggested_fix,
            embedding_text=rc.embedding_text,
            created_at=rc.created_at,
        )
        for rc in cases
    ]
    return RejectionCaseListResponse(items=items, total=total)
