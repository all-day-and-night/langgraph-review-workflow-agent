from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class ReviewDecisionItem(BaseModel):
    id: int
    review_id: int
    creative_id: str
    decision_type: str
    reason: str | None
    decided_by: str | None
    decided_at: datetime

    model_config = {"from_attributes": True}


class ReviewDecisionListResponse(BaseModel):
    items: list[ReviewDecisionItem]
    total: int


class RejectionCaseSummary(BaseModel):
    id: int
    violation_type: str
    policy_refs: list | None
    evidence_snippet: str | None
    suggested_fix: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class DecisionDetail(BaseModel):
    id: int
    decision_type: str
    reason: str | None
    final_text: dict | None
    decided_by: str | None
    decided_at: datetime
    rejection_cases: list[RejectionCaseSummary]

    model_config = {"from_attributes": True}


class ReviewDetailResponse(BaseModel):
    review_id: int
    creative_id: str
    creative_data: dict
    risk_flags: list | None
    citations: list | None
    suggested_fixes: list | None
    risk_score: int | None
    missing_disclosures: list | None
    evidence_sufficiency: str | None
    draft_summary: str | None
    decisions: list[DecisionDetail]


class RejectionCaseItem(BaseModel):
    id: int
    decision_id: int
    violation_type: str
    policy_refs: list | None
    evidence_snippet: str | None
    suggested_fix: str | None
    embedding_text: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class RejectionCaseListResponse(BaseModel):
    items: list[RejectionCaseItem]
    total: int


class RejectionSearchHit(BaseModel):
    case_id: int
    violation_type: str
    evidence_snippet: str | None
    suggested_fix: str | None
    policy_refs: list | None
    score: float


class RejectionSearchResponse(BaseModel):
    hits: list[RejectionSearchHit]
