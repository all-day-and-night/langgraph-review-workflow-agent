from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class RejectionDetail(BaseModel):
    """반려 시 감사/재현용 구조화 필드."""

    violation_type: str = Field(
        ...,
        description="예: 과장표현, 수익보장 오해, 필수고지 누락, 리스크고지 부족, 기타",
    )
    policy_refs: list[str] = Field(
        default_factory=list,
        description="근거 정책 문서 id 또는 파일명 (예: ADP-001)",
    )
    evidence_snippet: str | None = Field(
        default=None,
        description="근거로 사용한 문서 스니펫(재현/감사용)",
    )
    suggested_fix: str | None = Field(
        default=None,
        description="수정 방향(문구 교체·완화·고지 추가 등)",
    )


class DecisionPayload(BaseModel):
    decision: Literal["approve", "edit", "reject"]
    reason: str | None = None
    final_text: dict[str, Any] | None = None
    rejection_detail: RejectionDetail | None = None
    decided_by: str | None = None
