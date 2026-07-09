from __future__ import annotations

from pydantic import BaseModel, Field


class MetricsSummary(BaseModel):
    total_reviews: int = Field(default=0, ge=0)
    avg_latency_ms: float | None = Field(default=None, ge=0)
    p95_latency_ms: float | None = Field(default=None, ge=0)
    citation_coverage_rate: float | None = Field(default=None, ge=0.0, le=1.0)
    approve_rate: float | None = Field(default=None, ge=0.0, le=1.0)
    edit_rate: float | None = Field(default=None, ge=0.0, le=1.0)
    reject_rate: float | None = Field(default=None, ge=0.0, le=1.0)
