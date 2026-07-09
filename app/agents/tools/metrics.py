from __future__ import annotations

from langchain_core.tools import tool

from app.services.metrics.summary import fetch_metrics_summary


@tool(parse_docstring=True)
async def get_metrics() -> dict:
    """누적 심사 지표(승인율, 반려율, 평균 지연 등)를 조회합니다."""
    metrics = await fetch_metrics_summary()
    return metrics.model_dump()
