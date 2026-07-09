from __future__ import annotations

from fastapi import APIRouter, Query

from app.schemas.history import (
    RejectionCaseListResponse,
    RejectionSearchHit,
    RejectionSearchResponse,
)
from app.services.retrieval_service import search_rejection_cases
from app.services.review_history_service import list_rejection_cases

router = APIRouter()


@router.get("/rejections", response_model=RejectionCaseListResponse)
async def list_rejections(
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
) -> RejectionCaseListResponse:
    return await list_rejection_cases(limit=limit, offset=offset)


@router.get("/rejections/search", response_model=RejectionSearchResponse)
async def search_rejections(
    q: str = Query(..., min_length=1, description="검색어"),
    top_k: int = Query(10, ge=1, le=50),
) -> RejectionSearchResponse:
    hits = await search_rejection_cases(q, top_k=top_k)
    return RejectionSearchResponse(
        hits=[
            RejectionSearchHit(
                case_id=h.case_id,
                violation_type=h.violation_type,
                evidence_snippet=h.evidence_snippet,
                suggested_fix=h.suggested_fix,
                policy_refs=h.policy_refs,
                score=h.score,
            )
            for h in hits
        ]
    )
