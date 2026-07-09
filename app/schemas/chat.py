from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    thread_id: str = Field(min_length=1)
    message: str | None = Field(default=None, description="User message (new turn)")
    resume_payload: Any = Field(
        default=None,
        description="Resume payload for interrupted graph (clarification answer or HITL decision)",
    )
