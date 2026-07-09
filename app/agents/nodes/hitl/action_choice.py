from __future__ import annotations

from langgraph.types import interrupt

from app.agents.nodes.hitl.extractors import extract_action
from app.schemas.hitl import create_hitl_payload


def hitl_action_choice(state: dict) -> dict:
    """First interrupt: present the review draft and collect approve/edit/reject."""
    draft = state.get("pending_draft") or {}
    payload = create_hitl_payload(
        hitl_type="action_choice",
        name="review_action_choice",
        message="검토 초안을 확인하고 승인·수정·반려 중 하나를 선택하세요.",
        ui_schema=[],
        bottom_ui_schema=[],
        context={
            "draft": draft,
            "recommended_action": draft.get("recommended_action", "approve"),
        },
    )
    raw = interrupt(payload)
    action = extract_action(raw)
    return {"hitl_action": action, "hitl_form_values": None}
