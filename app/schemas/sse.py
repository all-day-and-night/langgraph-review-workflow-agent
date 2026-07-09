from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class InfoResponse(BaseModel):
    """chat_started / chat_ended payload."""

    status: str = "ok"
    thread_id: str
    checkpoint_id: str | None = None
    assistant_text: str | None = Field(
        default=None,
        description="Accumulated assistant text for this turn (chat_ended).",
    )


class ChunkResponse(BaseModel):
    """chat_message payload (text delta)."""

    content: str


class ToolChunkResponse(BaseModel):
    """chat_tool_* payload."""

    args: dict | str | None = None
    tool_call_id: str | None = None
    tool_name: str | None = None
    error: str | None = None
    output: Any | None = None


class InterruptResponse(BaseModel):
    """chat_interrupt payload."""

    thread_id: str
    payload: dict | str | list[Any]


class HitlResponse(BaseModel):
    """hitl payload (UI schema)."""

    model_config = ConfigDict(extra="allow")

    type: str = ""
    name: str = ""
    message: str = ""
    ui_schema: list[dict[str, Any]] = Field(default_factory=list)
    bottom_ui_schema: list[dict[str, Any]] = Field(default_factory=list)
    context: dict[str, Any] | None = None
