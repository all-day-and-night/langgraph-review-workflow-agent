from __future__ import annotations

import json
import re

from langchain_core.messages import BaseMessage, HumanMessage, ToolMessage

_CREATIVE_ID_RE = re.compile(r"\b(AD-[A-Za-z0-9_-]+)\b")


def find_tool_result(messages: list[BaseMessage], tool_name: str) -> dict | None:
    """Return the last ToolMessage content for *tool_name*, or None if not found."""
    for msg in reversed(messages):
        if isinstance(msg, ToolMessage) and msg.name == tool_name:
            try:
                result = json.loads(msg.content)
                if isinstance(result, dict):
                    return result
            except (json.JSONDecodeError, TypeError):
                pass
    return None


def find_tool_result_after_last_named(
    messages: list[BaseMessage],
    tool_name: str,
    *,
    after_tool_name: str,
) -> dict | None:
    """Return the last *tool_name* result that appears **after** the last *after_tool_name*.

    Used so ``submit_review_draft`` binds ``load_creative`` to the current review cycle:
    without this, a follow-up question in the same thread can reuse the previous
    ``load_creative`` ToolMessage when the model skips a fresh load call.
    """
    boundary = -1
    for i in range(len(messages) - 1, -1, -1):
        msg = messages[i]
        if isinstance(msg, ToolMessage) and msg.name == after_tool_name:
            boundary = i
            break
    segment = messages[boundary + 1 :] if boundary >= 0 else messages
    for msg in reversed(segment):
        if isinstance(msg, ToolMessage) and msg.name == tool_name:
            try:
                result = json.loads(msg.content)
                if isinstance(result, dict):
                    return result
            except (json.JSONDecodeError, TypeError):
                pass
    return None


def message_text(msg: BaseMessage) -> str:
    """Flatten a message's content to a plain string."""
    content = msg.content
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict):
                t = block.get("text")
                if isinstance(t, str):
                    parts.append(t)
        return "\n".join(parts) if parts else ""
    return str(content)


def collect_creative_id_candidates(
    draft_summary: str,
    messages: list[BaseMessage],
) -> list[str]:
    """Infer possible creative IDs when ``load_creative`` was skipped.

    Order: mentions in *draft_summary* first, then recent user ``HumanMessage``
    bodies (skipping ``[심사 완료]`` summaries from save_node).
    """
    seen: set[str] = set()
    out: list[str] = []

    def push(raw: str) -> None:
        cid = raw.strip()
        if cid and cid not in seen:
            seen.add(cid)
            out.append(cid)

    for m in _CREATIVE_ID_RE.finditer(draft_summary or ""):
        push(m.group(1))
    for msg in reversed(messages):
        if not isinstance(msg, HumanMessage):
            continue
        body = message_text(msg)
        if "[심사 완료]" in body:
            continue
        for m in _CREATIVE_ID_RE.finditer(body):
            push(m.group(1))
    return out


def risk_tier(score: int) -> str:
    """Map a 0-100 risk score to a low/middle/high tier label."""
    s = max(0, min(100, int(score)))
    if s <= 33:
        return "low"
    if s <= 66:
        return "middle"
    return "high"
