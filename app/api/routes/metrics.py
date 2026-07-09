from __future__ import annotations

from fastapi import APIRouter

from app.schemas.metrics import MetricsSummary
from app.services.metrics.summary import fetch_metrics_summary

router = APIRouter()


@router.get("/metrics/summary", response_model=MetricsSummary)
async def metrics_summary() -> MetricsSummary:
    return await fetch_metrics_summary()
