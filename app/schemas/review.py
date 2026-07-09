from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class RiskFlag(BaseModel):
    type: str
    severity: str
    reason: str


class Citation(BaseModel):
    doc_id: str | int
    snippet: str
    score: float


class SuggestedFix(BaseModel):
    before: str
    after: str
    why: str


class ReviewDraft(BaseModel):
    creative_id: str | None = None
    risk_flags: list[RiskFlag] = Field(default_factory=list)
    citations: list[Citation] = Field(default_factory=list)
    missing_disclosures: list[str] = Field(default_factory=list)
    suggested_fixes: list[SuggestedFix] = Field(default_factory=list)
    risk_score: int | None = Field(default=None, ge=0, le=100)
    evidence_sufficiency: Literal["sufficient", "insufficient"] | None = None
    draft_summary: str | None = None
    recommended_action: Literal["approve", "edit", "reject"] | None = None
