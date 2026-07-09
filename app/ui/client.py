from __future__ import annotations

import json
import os
from collections.abc import Generator
from typing import Any

import httpx

_DEFAULT_API_BASE = "http://127.0.0.1:8000"


def get_api_base() -> str:
    """httpx용 API 루트. 빈 env, 프로토콜 생략(예: 127.0.0.1:8000)을 보정한다."""
    raw = os.environ.get("API_BASE_URL")
    if raw is None:
        s = _DEFAULT_API_BASE
    else:
        s = raw.strip() or _DEFAULT_API_BASE
    s = s.rstrip("/")
    if not s.startswith(("http://", "https://")):
        s = f"http://{s.lstrip('/')}"
    return s


def stream_chat(
    thread_id: str,
    message: str | None = None,
    *,
    resume_payload: Any = None,
) -> Generator[dict[str, Any], None, None]:
    """POST /chat/stream SSE 스트림을 파싱하여 이벤트 dict를 yield한다.

    interrupt 상태이면 message가 자동으로 Command(resume=...)로 전환된다 (서버 측).
    resume_payload를 명시하면 해당 값을 직접 resume 값으로 전송한다.
    """
    url = f"{get_api_base()}/api/v1/chat/stream"
    body: dict[str, Any] = {"thread_id": thread_id}
    if message is not None:
        body["message"] = message
    if resume_payload is not None:
        body["resume_payload"] = resume_payload
    with httpx.Client(timeout=180.0) as client:
        with client.stream("POST", url, json=body) as r:
            r.raise_for_status()
            event_type: str | None = None
            for line in r.iter_lines():
                if line.startswith("event:"):
                    event_type = line[6:].strip()
                elif line.startswith("data:") and event_type:
                    try:
                        payload = json.loads(line[5:].strip())
                    except json.JSONDecodeError:
                        payload = {}
                    yield {"event": event_type, **payload}
                    event_type = None


def get_metrics_summary() -> dict[str, Any]:
    url = f"{get_api_base()}/api/v1/metrics/summary"
    with httpx.Client(timeout=30.0) as client:
        r = client.get(url)
        r.raise_for_status()
        return r.json()


def list_policies() -> dict[str, Any]:
    url = f"{get_api_base()}/api/v1/policies"
    with httpx.Client(timeout=30.0) as client:
        r = client.get(url)
        r.raise_for_status()
        return r.json()


def list_review_decisions(
    decision_type: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    limit: int = 100,
    offset: int = 0,
) -> dict[str, Any]:
    url = f"{get_api_base()}/api/v1/reviews"
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    if decision_type:
        params["decision_type"] = decision_type
    if date_from:
        params["date_from"] = date_from
    if date_to:
        params["date_to"] = date_to
    with httpx.Client(timeout=30.0) as client:
        r = client.get(url, params=params)
        r.raise_for_status()
        return r.json()


def get_review_detail(review_id: int) -> dict[str, Any]:
    url = f"{get_api_base()}/api/v1/reviews/{review_id}"
    with httpx.Client(timeout=30.0) as client:
        r = client.get(url)
        r.raise_for_status()
        return r.json()


def list_rejection_cases(limit: int = 100, offset: int = 0) -> dict[str, Any]:
    url = f"{get_api_base()}/api/v1/rejections"
    with httpx.Client(timeout=30.0) as client:
        r = client.get(url, params={"limit": limit, "offset": offset})
        r.raise_for_status()
        return r.json()


def search_rejection_cases_api(q: str, top_k: int = 10) -> dict[str, Any]:
    url = f"{get_api_base()}/api/v1/rejections/search"
    with httpx.Client(timeout=60.0) as client:
        r = client.get(url, params={"q": q, "top_k": top_k})
        r.raise_for_status()
        return r.json()


def ingest_policy(
    policy_id: str,
    title: str,
    content: str,
    category: str | None,
) -> dict[str, Any]:
    url = f"{get_api_base()}/api/v1/policies/ingest"
    body: dict[str, Any] = {
        "policy_id": policy_id,
        "title": title,
        "content": content,
    }
    if category:
        body["category"] = category
    with httpx.Client(timeout=120.0) as client:
        r = client.post(url, json=body)
        r.raise_for_status()
        return r.json()
