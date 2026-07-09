from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, HTTPException, Query

from app.schemas.history import ReviewDecisionListResponse, ReviewDetailResponse
from app.services.review_history_service import get_review_detail, list_review_decisions

router = APIRouter()


@router.get("/reviews", response_model=ReviewDecisionListResponse)
async def list_reviews(
    decision_type: str | None = Query(None, description="approve | edit | reject"),
    date_from: datetime | None = Query(None, description="ISO 날짜 (예: 2026-01-01)"),
    date_to: datetime | None = Query(None, description="ISO 날짜 (예: 2026-12-31)"),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
) -> ReviewDecisionListResponse:
    return await list_review_decisions(
        decision_type=decision_type,
        date_from=date_from,
        date_to=date_to,
        limit=limit,
        offset=offset,
    )


@router.get("/reviews/{review_id}", response_model=ReviewDetailResponse)
async def get_review(review_id: int) -> ReviewDetailResponse:
    result = await get_review_detail(review_id)
    if result is None:
        raise HTTPException(status_code=404, detail=f"Review {review_id} not found")
    return result
