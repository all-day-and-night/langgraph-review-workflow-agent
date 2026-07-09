from __future__ import annotations

from app.core.llmops.factory import LLMOpsFactory
from app.core.llmops.phoenix.tracer import PhoenixTracer
from app.core.trace.tracer import Tracer


class PhoenixLLMOpsFactory(LLMOpsFactory):
    def __init__(self) -> None:
        self._tracer: Tracer | None = None

    def create_tracer(self) -> Tracer:
        if self._tracer is None:
            self._tracer = PhoenixTracer()
        return self._tracer
