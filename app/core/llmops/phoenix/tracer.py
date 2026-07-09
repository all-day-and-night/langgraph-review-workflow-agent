"""OpenTelemetry + OpenInference export to Phoenix-compatible OTLP HTTP endpoint."""

from __future__ import annotations

import os
from collections.abc import AsyncGenerator, Callable
from typing import Any

from langchain_core.messages import BaseMessage
from openinference.instrumentation.langchain import LangChainInstrumentor
from opentelemetry import trace as trace_api
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, SimpleSpanProcessor

from app.core.config import get_settings
from app.core.constants.trace import TraceTag
from app.core.trace.tracer import Tracer

_registered = False
_tracer_provider: TracerProvider | None = None


def _ensure_phoenix_registered() -> None:
    """Configure OTLP HTTP exporter (Phoenix UI) and LangChain auto-instrumentation."""
    global _registered, _tracer_provider
    if _registered:
        return
    settings = get_settings()

    endpoint = os.getenv("PHOENIX_TRACE_ENDPOINT", "http://localhost:6006/v1/traces")
    headers: dict[str, str] | None = None
    if api_key := os.getenv("PHOENIX_API_KEY"):
        headers = {"authorization": f"Bearer {api_key}"}

    resource = Resource.create(
        {
            "service.name": settings.project_name,
            "openinference.project.name": settings.project_name,
        }
    )
    provider = TracerProvider(resource=resource)
    exporter = OTLPSpanExporter(endpoint=endpoint, headers=headers)

    if settings.app_env == "local":
        provider.add_span_processor(SimpleSpanProcessor(exporter))
    else:
        provider.add_span_processor(BatchSpanProcessor(exporter))

    trace_api.set_tracer_provider(provider)
    LangChainInstrumentor().instrument(tracer_provider=provider)

    _tracer_provider = provider
    _registered = True


class PhoenixTracer(Tracer):
    """OTel tracer; LangChain spans go to Phoenix via OTLP."""

    def __init__(self) -> None:
        _ensure_phoenix_registered()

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
