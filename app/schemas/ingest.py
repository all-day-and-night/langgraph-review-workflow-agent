from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class PolicyIngestRequest(BaseModel):
    policy_id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    content: str = Field(min_length=1)
    category: str | None = None


class PolicyIngestResponse(BaseModel):
    policy_id: str
    title: str
    chunk_count: int


class PolicyListItem(BaseModel):
    policy_id: str
    title: str
    category: str | None = None
    chunk_count: int = 0
    created_at: datetime


class PolicyListResponse(BaseModel):
    items: list[PolicyListItem] = Field(default_factory=list)
