from __future__ import annotations

import logging
from collections.abc import Callable
from typing import ClassVar

from langgraph.graph.state import CompiledStateGraph

logger = logging.getLogger(__name__)


class AgentRegistry:
    """In-process registry of compiled LangGraph agents (reference-style)."""

    _agents: ClassVar[dict[str, CompiledStateGraph]] = {}
    _factories: ClassVar[dict[str, Callable[[], CompiledStateGraph]]] = {}

    @classmethod
    def register(
        cls,
        name: str,
        agent: CompiledStateGraph | None = None,
        *,
        agent_factory: Callable[[], CompiledStateGraph] | None = None,
    ) -> None:
        if agent is not None and agent_factory is not None:
            raise ValueError("Provide only one of agent or agent_factory")
        if agent_factory is not None:
            cls._factories[name] = agent_factory
            cls._agents.pop(name, None)
        elif agent is not None:
            cls._agents[name] = agent
            cls._factories.pop(name, None)
        else:
            raise ValueError("agent or agent_factory is required")
        logger.debug("Registered agent %r", name)

    @classmethod
    def get(cls, name: str) -> CompiledStateGraph:
        if name in cls._factories:
            return cls._factories[name]()
        if name in cls._agents:
            return cls._agents[name]
        raise KeyError(f"Agent '{name}' not registered. Call register() first.")

    @classmethod
    def has(cls, name: str) -> bool:
        return name in cls._agents or name in cls._factories

    @classmethod
    def list_agents(cls) -> list[str]:
        return sorted(set(cls._agents) | set(cls._factories))

    @classmethod
    def clear(cls) -> None:
        cls._agents.clear()
        cls._factories.clear()

    @classmethod
    def print_agents(cls) -> None:
        agents = cls.list_agents()
        logger.info("Registered agents: %s", agents)


# Backwards-compatible module-level API
def register(name: str, agent: CompiledStateGraph | None = None, **kwargs: object) -> None:
    """Register an agent. Prefer ``AgentRegistry.register``."""
    factory = kwargs.get("agent_factory")
    AgentRegistry.register(
        name,
        agent,
        agent_factory=factory if callable(factory) else None,
    )


def get(name: str) -> CompiledStateGraph:
    return AgentRegistry.get(name)


def has(name: str) -> bool:
    return AgentRegistry.has(name)


def clear() -> None:
    AgentRegistry.clear()
