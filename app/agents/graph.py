"""Compliance agent graph — wiring only.

Flow:
  reset_node (clear stale HITL state)
    → agent (create_agent subgraph: model ↔ tools ReAct loop)
      → hitl_action_choice  when pending_draft is set after submit_review_draft
      → END                 otherwise
  hitl_action_choice → hitl_detail_form → save_node → END
"""
from __future__ import annotations

from langchain.agents import create_agent
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, StateGraph
from langgraph.graph.state import CompiledStateGraph

from app.agents.llm import get_chat_model
from app.agents.nodes import hitl_action_choice, hitl_detail_form, save_node
from app.agents.nodes.cleanup_node import reset_node
from app.agents.routing import route_after_react
from app.agents.state import ComplianceState
from app.agents.tools import ALL_TOOLS
from app.prompts.review_agent import SYSTEM_PROMPT


def build_compliance_agent(checkpointer: BaseCheckpointSaver) -> CompiledStateGraph:
    """Build and compile the compliance agent graph. Called once at application startup."""
    agent = create_agent(
        model=get_chat_model(),
        tools=ALL_TOOLS,
        system_prompt=SYSTEM_PROMPT,
        state_schema=ComplianceState,
        name="agent",
    )

    graph: StateGraph = StateGraph(ComplianceState)

    graph.add_node("reset_node", reset_node)
    graph.add_node("agent", agent)
    graph.add_node("hitl_action_choice", hitl_action_choice)
    graph.add_node("hitl_detail_form", hitl_detail_form)
    graph.add_node("save_node", save_node)

    graph.set_entry_point("reset_node")
    graph.add_edge("reset_node", "agent")
    graph.add_conditional_edges(
        "agent",
        route_after_react,
        {"hitl_action_choice": "hitl_action_choice", END: END},
    )
    graph.add_edge("hitl_action_choice", "hitl_detail_form")
    graph.add_edge("hitl_detail_form", "save_node")
    graph.add_edge("save_node", END)

    return graph.compile(checkpointer=checkpointer)
