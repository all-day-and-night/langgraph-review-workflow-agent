from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import AsyncGenerator, Callable
from typing import Any

from langchain_core.messages import BaseMessage

from app.core.config import get_settings
from app.core.constants.trace import TraceTag


class Tracer(ABC):
    @abstractmethod
    def stream(self, func: AsyncGenerator):
        """Wrap an async generator for streaming (e.g. SSE)."""

    @abstractmethod
    def invoke(self, func: Callable):
        """Wrap an async callable for invoke-style runs."""

    @abstractmethod
    def node(
        self,
        *,
        name: str | None = None,
        project_name: str | None = None,
        kind: Any | None = None,
        tag: TraceTag | None = None,
    ):
        """Decorator for graph nodes / steps."""

    @abstractmethod
    def evaluation(self, func: Callable):
        """Decorator for evaluation runs."""

    @abstractmethod
    def fetch_messages(self, trace_id: str) -> list[BaseMessage] | None:
        """Optional: fetch messages for a trace (Phoenix-specific)."""


class NoopTracer(Tracer):
    """No-op tracer when Phoenix is disabled or unavailable."""

    def stream(self, func: AsyncGenerator):
        return func

    def invoke(self, func: Callable):
        return func

    def node(
        self,
        *,
        name: str | None = None,
        project_name: str | None = None,
        kind: Any | None = None,
        tag: TraceTag | None = None,
    ):
        def decorator(func: Callable) -> Callable:
            return func

        return decorator

    def evaluation(self, func: Callable):
        return func

    def fetch_messages(self, trace_id: str) -> list[BaseMessage] | None:
        return None


def default_project_name() -> str:
    return get_settings().project_name
