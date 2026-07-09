from __future__ import annotations

from typing import NotRequired

from langchain.agents.middleware.types import AgentState


class ComplianceState(AgentState):
    """Graph state extending AgentState.

    AgentState already includes:
      messages: Annotated[list[AnyMessage], add_messages]

    HITL fields are NotRequired so InjectedState in tools does not
    force them to appear in LangChain tool-arg validation (see submit_review_draft).
    """

    pending_draft: NotRequired[dict | None]
    hitl_action: NotRequired[str | None]
    hitl_form_values: NotRequired[dict | None]
