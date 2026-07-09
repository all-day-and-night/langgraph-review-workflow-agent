from __future__ import annotations

from typing import Any

_VALID_ACTIONS = frozenset({"approve", "edit", "reject"})


def extract_action(raw: Any) -> str:
    """Pull the decision action string from an interrupt resume value."""
    if isinstance(raw, dict):
        vals: dict[str, Any] = raw.get("values") or {}
        action = (
            raw.get("action")
            or raw.get("decision")
            or vals.get("action")
            or vals.get("decision", "approve")
        )
    else:
        action = str(raw)
    action = str(action).strip().lower()
    return action if action in _VALID_ACTIONS else "approve"


def extract_values(raw: Any) -> dict[str, Any]:
    """Pull the form field values from an interrupt resume value."""
    if isinstance(raw, dict):
        vals = raw.get("values")
        if isinstance(vals, dict):
            return dict(vals)
        return {k: v for k, v in raw.items() if k not in ("type", "message", "action")}
    return {}
