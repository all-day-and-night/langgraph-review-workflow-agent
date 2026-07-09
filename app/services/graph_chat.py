from __future__ import annotations

import json
from collections.abc import AsyncIterator, Sequence
from typing import Any

from langchain_core.messages import AIMessage, AIMessageChunk, BaseMessage, ToolMessage
from langchain_core.runnables import RunnableConfig
from langgraph._internal._constants import INTERRUPT
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Interrupt
from pydantic import BaseModel, Field
from sse_starlette.event import JSONServerSentEvent

from app.core.config import get_settings
from app.core.constants.event import EventType
from app.schemas.sse import (
    ChunkResponse,
    HitlResponse,
    InterruptResponse,
    ToolChunkResponse,
)

INTERRUPT_KEY = "__interrupt__"


def _parse_stream_chunk(raw: Any) -> tuple[str, Any] | None:
    if not isinstance(raw, tuple) or len(raw) < 2:
        return None
    if len(raw) == 2:
        return raw[0], raw[1]
    if len(raw) == 3:
        return raw[1], raw[2]
    return None


def _chunk_text(msg: BaseMessage) -> str:
    raw = getattr(msg, "content", msg)
    if isinstance(raw, str):
        return raw
    if isinstance(raw, list):
        return "".join(
            part.get("text", "")
            for part in raw
            if isinstance(part, dict) and part.get("type") == "text"
        )
    return ""


def _tool_output_to_dict(output: Any) -> dict | list | None:
    if isinstance(output, dict | list):
        return output
    content = getattr(output, "content", None)
    if content is None:
        return None
    if isinstance(content, dict | list):
        return content
    try:
        return json.loads(content)
    except (json.JSONDecodeError, TypeError):
        return {"raw": str(content)}


def interrupt_value_to_dict(value: Any) -> dict | list | str:
    if isinstance(value, dict | list):
        return value
    return str(value)


def _extract_interrupt_tuple(payload: dict[str, Any]) -> tuple[Any, ...] | None:
    """Find ``__interrupt__`` writes in an *updates* chunk (top-level or nested)."""
    if INTERRUPT in payload:
        t = payload[INTERRUPT]
        if t is not None and len(t) > 0:
            return tuple(t) if not isinstance(t, tuple) else t
    for v in payload.values():
        if isinstance(v, dict):
            got = _extract_interrupt_tuple(v)
            if got:
                return got
    return None


async def create_event_stream(
    agent: CompiledStateGraph,
    graph_input: Any,
    config: RunnableConfig,
    *,
    thread_id: str,
) -> AsyncIterator[JSONServerSentEvent]:
    """Stream LangGraph ``astream`` with messages/updates/custom modes → structured SSE."""
    settings = get_settings()
    assistant_text = ""

    # Tool call streaming accumulators (streaming_debug)
    _sent_start: set[str] = set()
    _args_acc: dict[str, str] = {}
    _emitted_available: set[str] = set()

    stream = agent.astream(
        graph_input,
        config=config,
        stream_mode=["messages", "updates", "custom"],
        subgraphs=True,
    )

    async for raw in stream:
        parsed = _parse_stream_chunk(raw)
        if parsed is None:
            continue
        mode, payload = parsed

        if mode == "messages":
            if not isinstance(payload, tuple) or len(payload) != 2:
                continue
            msg, _meta = payload
            if isinstance(msg, AIMessageChunk):
                text = _chunk_text(msg)
                if text:
                    assistant_text += text
                    yield JSONServerSentEvent(
                        event=EventType.CHAT_MESSAGE.value,
                        data=ChunkResponse(content=text).model_dump(),
                    )
                if settings.streaming_debug:
                    for tc in getattr(msg, "tool_call_chunks", None) or []:
                        if not isinstance(tc, dict):
                            continue
                        tid = tc.get("id") or ""
                        name = tc.get("name")
                        args_piece = tc.get("args") or ""
                        if tid and tid not in _sent_start and name:
                            _sent_start.add(tid)
                            yield JSONServerSentEvent(
                                event=EventType.CHAT_TOOL_INPUT_START.value,
                                data=ToolChunkResponse(
                                    tool_call_id=tid or None,
                                    tool_name=name,
                                ).model_dump(exclude_none=True),
                            )
                        if tid:
                            _args_acc[tid] = _args_acc.get(tid, "") + args_piece
                            blob = _args_acc[tid]
                            try:
                                parsed_args = json.loads(blob) if blob.strip() else {}
                            except json.JSONDecodeError:
                                parsed_args = None
                            if (
                                isinstance(parsed_args, dict)
                                and tid
                                and tid not in _emitted_available
                            ):
                                _emitted_available.add(tid)
                                yield JSONServerSentEvent(
                                    event=EventType.CHAT_TOOL_INPUT_AVAILABLE.value,
                                    data=ToolChunkResponse(
                                        tool_call_id=tid or None,
                                        tool_name=name,
                                        args=parsed_args,
                                    ).model_dump(exclude_none=True),
                                )
                continue

            if isinstance(msg, AIMessage) and not isinstance(msg, AIMessageChunk):
                text = _chunk_text(msg)
                if text:
                    assistant_text += text
                    yield JSONServerSentEvent(
                        event=EventType.CHAT_MESSAGE.value,
                        data=ChunkResponse(content=text).model_dump(),
                    )
                continue

            if isinstance(msg, ToolMessage):
                out = _tool_output_to_dict(msg)
                yield JSONServerSentEvent(
                    event=EventType.CHAT_TOOL_OUTPUT_AVAILABLE.value,
                    data=ToolChunkResponse(
                        tool_name=msg.name,
                        tool_call_id=getattr(msg, "tool_call_id", None),
                        output=out,
                    ).model_dump(exclude_none=True),
                )
            continue

        if mode == "updates":
            if not isinstance(payload, dict):
                continue
            interrupt_tuple = _extract_interrupt_tuple(payload)
            if not interrupt_tuple:
                continue
            first = interrupt_tuple[0]
            if isinstance(first, Interrupt):
                value = first.value
            else:
                value = getattr(first, "value", first)
            if isinstance(value, dict) and "ui_schema" in value:
                try:
                    data = HitlResponse.model_validate(value).model_dump()
                except Exception:
                    data = value
                yield JSONServerSentEvent(event=EventType.HITL.value, data=data)
            else:
                pl = interrupt_value_to_dict(value)
                yield JSONServerSentEvent(
                    event=EventType.CHAT_INTERRUPT.value,
                    data=InterruptResponse(thread_id=thread_id, payload=pl).model_dump(),
                )
            continue

        if mode == "custom":
            if isinstance(payload, dict) and payload.get("event") == "decision_saved":
                inner = payload.get("data", payload)
                yield JSONServerSentEvent(
                    event=EventType.DECISION_SAVED.value,
                    data=inner if isinstance(inner, dict) else {"data": inner},
                )
            elif (
                isinstance(payload, tuple)
                and len(payload) == 2
                and payload[0] == "decision_saved"
            ):
                yield JSONServerSentEvent(
                    event=EventType.DECISION_SAVED.value,
                    data=payload[1] if isinstance(payload[1], dict) else {"data": payload[1]},
                )
            continue

    yield JSONServerSentEvent(
        event=EventType.CHAT_ENDED.value,
        data={
            "status": "ok",
            "thread_id": thread_id,
            "assistant_text": assistant_text,
            "message": assistant_text,
        },
    )


# ── Legacy helpers (tests, CLI) ──


def interrupt_sequence_to_sse(interrupts: Sequence[Any]) -> str:
    """Legacy string SSE for non-EventSource clients (unused by API)."""
    if not interrupts:
        return _sse_line("interrupt", {"type": "unknown"})
    first = interrupts[0]
    value = getattr(first, "value", first) if not isinstance(first, dict) else first
    if isinstance(value, dict) and "ui_schema" in value:
        return _sse_line("hitl", value)
    payload = value if isinstance(value, dict | list) else str(value)
    return _sse_line("interrupt", {"payload": payload})


def _sse_line(event: str, data: Any) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


_VALID_DECISIONS = frozenset({"approve", "edit", "reject"})


def parse_resume_payload(message: str, payload: dict | None) -> dict:
    if isinstance(payload, dict) and payload.get("decision") in _VALID_DECISIONS:
        return payload
    text = (message or "").strip()
    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict) and parsed.get("decision") in _VALID_DECISIONS:
            return parsed
    except (json.JSONDecodeError, ValueError):
        pass
    if text in _VALID_DECISIONS:
        return {"decision": text}
    raise ValueError(
        f"Cannot parse decision from message={text!r} payload={payload!r}. "
        f"Expected one of {sorted(_VALID_DECISIONS)}."
    )


class ChatResponse(BaseModel):
    thread_id: str
    assistant_text: str = ""
    interrupted: bool = False
    interrupt_payload: Any = Field(default=None)


def chat_result_to_response(thread_id: str, result: Any) -> ChatResponse:
    if not isinstance(result, dict):
        return ChatResponse(thread_id=thread_id)
    messages = result.get("messages") or []
    text = ""
    if messages:
        last = messages[-1]
        text = getattr(last, "content", "") or ""
    ints = result.get(INTERRUPT_KEY) or []
    if ints:
        first = ints[0]
        pl = getattr(first, "value", first) if first is not None else {}
        return ChatResponse(
            thread_id=thread_id,
            assistant_text=text,
            interrupted=True,
            interrupt_payload=pl,
        )
    return ChatResponse(thread_id=thread_id, assistant_text=text)
