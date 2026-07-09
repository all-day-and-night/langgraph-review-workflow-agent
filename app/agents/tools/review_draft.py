from __future__ import annotations

import json
import time
from typing import Annotated, Literal

from langchain_core.messages import ToolMessage
from langchain_core.tools import InjectedToolCallId, tool
from langgraph.types import Command, interrupt

from app.agents.helpers import risk_tier
from app.schemas.hitl import ButtonUISchema, InputUISchema, TextUISchema, create_hitl_payload
from app.services.creative_service import get_creative_payload_by_id


@tool(parse_docstring=True)
async def submit_review_draft(
    creative_id: str,
    risk_flags: list[dict],
    missing_disclosures: list[str],
    risk_score: int,
    suggested_fixes: list[dict],
    draft_summary: str,
    recommended_action: Literal["approve", "edit", "reject"],
    citations: list[dict],
    evidence_sufficiency: Literal["sufficient", "insufficient"],
    evidence_warning: str | None = None,
    tool_call_id: Annotated[str, InjectedToolCallId] = "",
) -> Command:
    """컴플라이언스 검토 초안을 제출합니다. 검색과 분석을 완료한 후 반드시 마지막으로 호출하세요.

    Args:
        creative_id: 검토 대상 소재 ID. 사용자 발화에서 추출합니다 (예: AD-0001).
            소재 ID를 특정할 수 없으면 이 도구를 호출하지 말고 ask_clarification을 먼저 호출하세요.
        risk_flags: 위반 가능 항목 리스트. 각 항목은 type(짧은 레이블),
            severity(low|medium|high), reason(한국어 설명) 포함
        missing_disclosures: 누락된 필수 고지 문구 목록 (한국어 짧은 문구). 없으면 빈 배열.
        risk_score: 전체 위험도 0-100. 등급 구간: 0-33=low, 34-66=middle, 67-100=high
        suggested_fixes: 수정 제안 목록. 각 항목은 before(원문), after(수정안),
            why(이유, 한국어) 포함
        draft_summary: 전체 검토 의견 요약 (한국어, 2-5문장).
            검토 대상 소재 ID, 본문(body_text), 고지 문구(disclaimer_text)를 짚어 넣으세요.
        recommended_action: 권장 결정 (approve=저위험 승인 가능, edit=수정 필요, reject=심각한 위반)
        citations: 근거로 사용한 정책 문서 목록. 각 항목은 doc_id, snippet, score 포함
        evidence_sufficiency: 근거 충분성 (sufficient=충분, insufficient=부족)
        evidence_warning: 근거 부족 시 경고 메시지 (한국어), 충분하면 null
    """
    # creative_id 미전달 시 사용자에게 직접 재확인
    if not creative_id or not creative_id.strip():
        question = "검토할 소재 ID를 알 수 없습니다. 소재 ID(예: AD-0001)를 입력해 주세요."
        payload = create_hitl_payload(
            hitl_type="clarification",
            name="ask_clarification",
            message=question,
            ui_schema=[
                TextUISchema(name="", text=question),
                InputUISchema(name="creative_id", placeholder="소재 ID를 입력하세요 (예: AD-0001)"),
            ],
            bottom_ui_schema=[ButtonUISchema(name="", text="제출")],
            context={"missing_fields": ["creative_id"]},
        )
        response = interrupt(payload)
        if isinstance(response, dict):
            vals = response.get("values") or {}
            creative_id = str(vals.get("creative_id") or response.get("message", "")).strip()
        else:
            creative_id = str(response).strip()

    body_text = ""
    disclaimer_text = ""
    creative_data = await get_creative_payload_by_id(creative_id)
    if isinstance(creative_data, dict) and not creative_data.get("error"):
        body_text = str(creative_data.get("body_text", "") or "")
        disclaimer_text = str(creative_data.get("disclaimer_text", "") or "")

    score = int(risk_score or 0)
    draft: dict = {
        "creative_id": creative_id,
        "body_text": body_text,
        "disclaimer_text": disclaimer_text,
        "risk_flags": risk_flags or [],
        "missing_disclosures": missing_disclosures or [],
        "risk_score": score,
        "risk_tier": risk_tier(score),
        "suggested_fixes": suggested_fixes or [],
        "draft_summary": draft_summary or "",
        "recommended_action": recommended_action or "approve",
        "citations": citations or [],
        "evidence_sufficiency": evidence_sufficiency or "sufficient",
        "evidence_warning": evidence_warning,
        "_submitted_at_ms": int(time.time() * 1000),
    }

    tool_msg = ToolMessage(
        content=json.dumps({"status": "draft_ready_for_review"}),
        tool_call_id=tool_call_id,
        name="submit_review_draft",
    )
    return Command(update={"pending_draft": draft, "messages": [tool_msg]})
