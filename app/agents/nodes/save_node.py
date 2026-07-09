from __future__ import annotations

from typing import Literal, cast

from langchain_core.callbacks import dispatch_custom_event
from langchain_core.messages import HumanMessage

from app.services.review_service import normalize_rejection_detail, persist_human_review_result

_ACTION_KO = {"approve": "승인", "edit": "수정 반영", "reject": "반려"}


def _build_final_text(draft: dict, form_values: dict) -> dict:
    body_after = str(form_values.get("body_text") or draft.get("body_text") or "").strip()
    disc_after = str(
        form_values.get("disclaimer_text") or draft.get("disclaimer_text") or ""
    ).strip()
    return {
        "before": {
            "body_text": draft.get("body_text"),
            "disclaimer_text": draft.get("disclaimer_text"),
        },
        "after": {"body_text": body_after, "disclaimer_text": disc_after},
        "suggested_fixes_ref": draft.get("suggested_fixes") or [],
    }


def _parse_policy_refs(raw: object) -> list[str]:
    if isinstance(raw, list):
        return [str(x).strip() for x in raw if str(x).strip()]
    return [s.strip() for s in str(raw or "").split(",") if s.strip()]


async def save_node(state: dict) -> dict:
    print('END!')
    """Persist the human review decision and emit a decision_saved custom event."""
    draft = state.get("pending_draft") or {}
    action = state.get("hitl_action") or "approve"
    decision: Literal["approve", "edit", "reject"] = cast(
        Literal["approve", "edit", "reject"],
        action if action in ("approve", "edit", "reject") else "approve",
    )
    form_values: dict = dict(state.get("hitl_form_values") or {})

    reason = (form_values.get("reason") or "").strip() or None
    final_text = None
    rejection_detail_norm = None
    save_error = None

    if decision == "edit":
        final_text = _build_final_text(draft, form_values)
    elif decision == "reject":
        rejection_detail_raw = {
            "violation_type": str(form_values.get("violation_type", "") or "").strip(),
            "policy_refs": _parse_policy_refs(form_values.get("policy_refs", "")),
            "evidence_snippet": form_values.get("evidence_snippet") or None,
            "suggested_fix": form_values.get("suggested_fix") or None,
        }
        rejection_detail_norm = normalize_rejection_detail(rejection_detail_raw)
        if rejection_detail_norm is None:
            save_error = "반려 시 violation_type이 필요합니다."

    review_id = None
    metrics = None
    if save_error is None:
        try:
            review_id, metrics = await persist_human_review_result(
                creative_id=draft.get("creative_id", ""),
                creative=draft,
                human_decision=decision,
                human_reason=reason,
                final_text=final_text,
                decided_by=None,
                rejection_detail_norm=rejection_detail_norm,
                risk_flags=draft.get("risk_flags"),
                citations=draft.get("citations"),
                suggested_fixes=draft.get("suggested_fixes"),
                risk_score=draft.get("risk_score"),
                missing_disclosures=draft.get("missing_disclosures"),
                evidence_sufficiency=draft.get("evidence_sufficiency"),
                draft_summary=draft.get("draft_summary"),
            )
        except Exception as exc:
            save_error = f"DB 저장 실패: {exc}"

    save_result = {
        "review_id": review_id,
        "decision": action,
        "metrics": metrics.model_dump() if metrics else None,
        "error": save_error,
    }
    dispatch_custom_event("decision_saved", save_result)
    try:
        from langgraph.config import get_stream_writer

        get_stream_writer()({"event": "decision_saved", "data": save_result})
    except RuntimeError:
        pass

    action_ko = _ACTION_KO.get(decision, decision)
    creative_id = draft.get("creative_id", "")
    if save_error:
        summary = f"[심사 완료] {creative_id} — {action_ko} 처리됐으나 저장 오류: {save_error}"
    else:
        summary = f"[심사 완료] {creative_id} — {action_ko} 완료 (review_id: {review_id})"
        if reason:
            summary += f"\n사유: {reason}"

    return {
        "messages": [HumanMessage(content=summary)],
        "pending_draft": None,
        "hitl_action": None,
        "hitl_form_values": None,
    }
