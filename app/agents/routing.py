from __future__ import annotations

from langgraph.graph import END

from app.agents.state import ComplianceState


def route_after_react(state: ComplianceState) -> str:
    """After create_agent subgraph: go to HITL when a draft was submitted, else end."""
    if state.get("pending_draft") is not None:
        return "hitl_action_choice"
    return END
