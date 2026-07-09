from __future__ import annotations

from abc import ABC, abstractmethod

from app.core.config import get_settings
from app.core.constants.trace import LLMOps
from app.core.trace.tracer import NoopTracer, Tracer


class LLMOpsFactory(ABC):
    __factory: LLMOpsFactory | None = None

    @abstractmethod
    def create_tracer(self) -> Tracer:
        pass

    @classmethod
    def get_instance(cls) -> LLMOpsFactory:
        if cls.__factory is None:
            settings = get_settings()
            tracer_name = (settings.tracer or "").lower()
            if tracer_name in ("none", "noop", "disabled", ""):
                cls.__factory = NoopLLMOpsFactory()
            elif tracer_name == LLMOps.PHOENIX.value:
                from app.core.llmops.phoenix.factory import PhoenixLLMOpsFactory

                cls.__factory = PhoenixLLMOpsFactory()
            else:
                cls.__factory = NoopLLMOpsFactory()
        return cls.__factory


class NoopLLMOpsFactory(LLMOpsFactory):
    def create_tracer(self) -> Tracer:
        return NoopTracer()
