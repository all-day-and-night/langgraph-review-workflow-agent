#!/usr/bin/env python3
"""Run a single creative through the review graph and collect a terminal decision."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
import uuid
from pathlib import Path
from typing import Any

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from langchain_core.messages import HumanMessage
from langgraph.types import Command

from app.core.graph_runtime import get_review_graph, start_graph_runtime, stop_graph_runtime
from app.services.graph_chat import INTERRUPT_KEY, chat_result_to_response

_VIOLATION_MENU = (
    "1=과장표현 2=수익보장 오해 3=필수고지 누락 4=리스크고지 부족 5=기타(직접입력)"
)


def _resume_from_hitl_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Interrupt payload ``type``에 맞춰 터미널 입력을 받아 resume dict를 만든다."""
    ptype = str(payload.get("type", ""))

    if ptype == "action_choice":
        raw = input("결정 (approve / edit / reject): ").strip().lower()
        if raw not in {"approve", "edit", "reject"}:
            raise SystemExit("approve, edit, reject 중 하나를 입력하세요.")
        return {"type": "action_choice", "action": raw, "values": {"action": raw}}

    if ptype == "approve_form":
        reason = input("승인 메모 (선택): ").strip()
        return {"type": "approve_form", "message": "", "values": {"reason": reason}}

    if ptype == "edit_form":
        print("(Enter로 기본값 유지)")
        body = input("수정 후 본문: ").strip()
        disc = input("수정 후 고지 문구: ").strip()
        reason = input("수정 사유 (선택): ").strip()
        vals: dict[str, Any] = {}
        if body:
            vals["body_text"] = body
        if disc:
            vals["disclaimer_text"] = disc
        if reason:
            vals["reason"] = reason
        return {"type": "edit_form", "message": "", "values": vals}

    if ptype == "reject_form":
        print(f"violation_type ({_VIOLATION_MENU})")
        choice = input("번호(1-5) 또는 직접 문자열: ").strip()
        preset_map = {
            "1": "과장표현",
            "2": "수익보장 오해",
            "3": "필수고지 누락",
            "4": "리스크고지 부족",
            "5": "기타",
        }
        if choice in preset_map:
            vt = preset_map[choice]
            if vt == "기타":
                vt = input("기타 — violation_type 직접 입력 (필수): ").strip()
                if not vt:
                    raise SystemExit("violation_type을 입력하세요.")
        else:
            vt = choice
        if not vt:
            raise SystemExit("violation_type은 필수입니다.")
        refs_in = input("policy_refs (쉼표 구분, 선택): ").strip()
        ev = input("evidence_snippet (선택): ").strip()
        fix = input("suggested_fix (선택): ").strip()
        reason = input("반려 사유 요약 (선택): ").strip()
        vals = {
            "violation_type": vt,
            "policy_refs": refs_in,
            "evidence_snippet": ev,
            "suggested_fix": fix,
        }
        if reason:
            vals["reason"] = reason
        return {"type": "reject_form", "message": "", "values": vals}

    if ptype == "clarification":
        msg = input(f"답변 ({payload.get('message', '')}): ").strip()
        ctx = payload.get("context") or {}
        missing = ctx.get("missing_fields") or []
        out: dict[str, Any] = {"type": "clarification", "message": msg, "values": {}}
        for f in missing:
            out["values"][f] = msg
        return out

    print(f"알 수 없는 interrupt 타입: {ptype}", file=sys.stderr)
    raw = input("raw JSON resume (고급): ").strip()
    return json.loads(raw) if raw else {}


async def _run(creative_id: str, thread_id: str | None) -> None:
    await start_graph_runtime()
    try:
        graph = get_review_graph()
        tid = thread_id or f"cli-{uuid.uuid4().hex[:12]}"
        config = {"configurable": {"thread_id": tid}}
        user_msg = (
            f"소재 {creative_id}에 대해 광고 컴플라이언스 검토를 진행해 주세요. "
            f"creative_id는 {creative_id} 입니다."
        )
        result = await graph.ainvoke(
            {"messages": [HumanMessage(content=user_msg)]},
            config,
        )

        while isinstance(result, dict) and result.get(INTERRUPT_KEY):
            ints = result[INTERRUPT_KEY]
            first = ints[0] if ints else None
            payload = getattr(first, "value", first) if first is not None else {}
            print("\n--- HITL (interrupt) ---")
            print(
                json.dumps(payload, ensure_ascii=False, indent=2)
                if isinstance(payload, dict)
                else str(payload),
            )
            resp = chat_result_to_response(tid, result)
            print("\n--- API 스타일 요약 ---")
            print(resp.model_dump_json(indent=2, exclude_none=True))
            resume = _resume_from_hitl_payload(payload if isinstance(payload, dict) else {})
            result = await graph.ainvoke(Command(resume=resume), config)

        final = chat_result_to_response(tid, result)
        print("\n--- 최종 ---")
        print(final.model_dump_json(indent=2, exclude_none=True))
    finally:
        await stop_graph_runtime()


def main() -> None:
    parser = argparse.ArgumentParser(description="단건 소재 검토 + 터미널 결정")
    parser.add_argument(
        "--creative-id",
        required=True,
        help="DB의 creative_id (예: AD-0005)",
    )
    parser.add_argument(
        "--thread-id",
        default=None,
        help="체크포인트 스레드 ID (기본: 무작위 cli- 접두사)",
    )
    args = parser.parse_args()
    try:
        asyncio.run(_run(args.creative_id.strip(), args.thread_id))
    except KeyboardInterrupt:
        print("\n중단됨.", file=sys.stderr)
        raise SystemExit(130) from None


if __name__ == "__main__":
    main()
