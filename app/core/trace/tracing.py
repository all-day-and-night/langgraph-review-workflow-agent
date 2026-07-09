from __future__ import annotations

from app.core.llmops.factory import LLMOpsFactory
from app.core.trace.tracer import Tracer


def setup_tracing() -> Tracer:
    factory = LLMOpsFactory.get_instance()
    return factory.create_tracer()


tracing: Tracer = setup_tracing()
