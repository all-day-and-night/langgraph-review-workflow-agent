from __future__ import annotations

from langgraph.types import interrupt

from app.agents.nodes.hitl.extractors import extract_values
from app.agents.nodes.hitl.forms import build_detail_form


def hitl_detail_form(state: dict) -> dict:
    """Second interrupt: collect decision-specific form fields."""
    draft = state.get("pending_draft") or {}
    action = str(state.get("hitl_action") or "approve").strip().lower()
    if action not in ("approve", "edit", "reject"):
        action = "approve"

    payload = build_detail_form(action, draft)
    raw = interrupt(payload)
    form_values = extract_values(raw)
    return {"hitl_form_values": form_values}
