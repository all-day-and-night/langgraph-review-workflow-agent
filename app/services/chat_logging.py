"""채팅 스트림용 질의/응답 로그 헬퍼 (민감값 과다 출력 방지)."""

from __future__ import annotations

import json
from typing import Any

_LOG_TRUNC = 12_000


def summarize_resume_payload(payload: Any, *, max_len: int = 2000) -> str:
    """HITL 재개 등 ``resume_payload``를 로그용 짧은 문자열로 요약한다."""
    if payload is None:
        return "null"
    if isinstance(payload, dict):
        t = payload.get("type", "")
        keys = list(payload.keys())
        vals = payload.get("values")
        vk = list(vals.keys()) if isinstance(vals, dict) else None
        try:
            raw = json.dumps(payload, ensure_ascii=False)
        except (TypeError, ValueError):
            raw = repr(payload)
        if len(raw) > max_len:
            raw = raw[:max_len] + "…<truncated>"
        extra = f" values_keys={vk!r}" if vk is not None else ""
        return f"type={t!r} keys={keys!r}{extra} json={raw}"
    s = repr(payload)
    if len(s) > max_len:
        return s[:max_len] + "…<truncated>"
    return s


def truncate_for_log(text: str, *, max_len: int = _LOG_TRUNC) -> str:
    if len(text) <= max_len:
        return text
    return text[:max_len] + f"…<truncated {len(text)} chars>"
