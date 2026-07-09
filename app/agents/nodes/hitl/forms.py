from __future__ import annotations

from typing import Any

from app.schemas.hitl import (
    HumanInTheLoopUISchema,
    InputUISchema,
    LabelUISchema,
    TextAreaUISchema,
    create_hitl_payload,
)


def build_approve_form(draft: dict) -> dict[str, Any]:
    ui_schema: list[HumanInTheLoopUISchema] = [
        LabelUISchema(name="lbl_reason", text="승인 메모 (선택)"),
        TextAreaUISchema(
            name="reason",
            placeholder="내부 감사용 메모가 있으면 입력하세요.",
            default="",
            height=100,
        ),
    ]
    return create_hitl_payload(
        hitl_type="approve_form",
        name="approve_review",
        message="최종 승인을 확정합니다.",
        ui_schema=ui_schema,
        bottom_ui_schema=[],
        context={"draft": draft, "recommended_action": draft.get("recommended_action", "approve")},
    )


def build_edit_form(draft: dict) -> dict[str, Any]:
    ui_schema: list[HumanInTheLoopUISchema] = [
        LabelUISchema(name="lbl_body", text="본문"),
        TextAreaUISchema(
            name="body_text",
            placeholder="수정된 본문",
            default=str(draft.get("body_text") or ""),
            height=160,
        ),
        LabelUISchema(name="lbl_disc", text="고지 문구"),
        TextAreaUISchema(
            name="disclaimer_text",
            placeholder="수정된 고지",
            default=str(draft.get("disclaimer_text") or ""),
            height=120,
        ),
        LabelUISchema(name="lbl_reason_edit", text="수정 사유 (선택)"),
        TextAreaUISchema(
            name="reason",
            placeholder="감사 기록용",
            default="",
            height=80,
        ),
    ]
    return create_hitl_payload(
        hitl_type="edit_form",
        name="edit_review",
        message="반영할 최종 문구를 입력하세요.",
        ui_schema=ui_schema,
        bottom_ui_schema=[],
        context={"draft": draft, "recommended_action": draft.get("recommended_action", "approve")},
    )


def build_reject_form(draft: dict) -> dict[str, Any]:
    ui_schema: list[HumanInTheLoopUISchema] = [
        LabelUISchema(name="lbl_violation", text="위반 유형 *"),
        InputUISchema(
            name="violation_type",
            placeholder="예: 과장표현 / 수익보장 오해 / 필수고지 누락",
            default="",
        ),
        LabelUISchema(name="lbl_policy_refs", text="근거 정책 ID (쉼표 구분)"),
        InputUISchema(name="policy_refs", placeholder="ADP-001, ADP-002", default=""),
        LabelUISchema(name="lbl_evidence", text="근거 스니펫"),
        TextAreaUISchema(
            name="evidence_snippet",
            placeholder="문서 발췌 (감사·재현용)",
            default="",
            height=100,
        ),
        LabelUISchema(name="lbl_fix", text="수정 방향"),
        TextAreaUISchema(
            name="suggested_fix",
            placeholder="문구 교체·완화·고지 추가 등",
            default="",
            height=100,
        ),
        LabelUISchema(name="lbl_reason_rej", text="반려 사유 요약 (선택)"),
        TextAreaUISchema(
            name="reason",
            placeholder="추가 설명",
            default="",
            height=80,
        ),
    ]
    return create_hitl_payload(
        hitl_type="reject_form",
        name="reject_review",
        message="반려 사유를 구조화하여 입력하세요.",
        ui_schema=ui_schema,
        bottom_ui_schema=[],
        context={"draft": draft, "recommended_action": draft.get("recommended_action", "approve")},
    )


_FORM_BUILDERS = {
    "approve": build_approve_form,
    "edit": build_edit_form,
    "reject": build_reject_form,
}


def build_detail_form(action: str, draft: dict) -> dict[str, Any]:
    """Dispatch to the correct form builder for the given *action*."""
    builder = _FORM_BUILDERS.get(action, build_approve_form)
    return builder(draft)
