from __future__ import annotations

import json

from langchain_core.tools import tool
from langgraph.types import interrupt

from app.schemas.hitl import ButtonUISchema, InputUISchema, TextUISchema, create_hitl_payload


@tool(parse_docstring=True)
def ask_clarification(
    question: str,
    missing_fields: list[str],
) -> str:
    """검토에 필요한 정보가 부족할 때 사용자에게 되묻습니다.
    소재 ID 없이 검토 요청이 온 경우 등, 진행이 불가능할 때만 호출하세요.

    Args:
        question: 사용자에게 보여줄 질문 (한국어)
        missing_fields: 누락된 필드명 목록 (예: ["creative_id"])
    """
    fields_ui = [
        InputUISchema(name=f, placeholder=f"{f}을(를) 입력하세요")
        for f in missing_fields
    ]
    payload = create_hitl_payload(
        hitl_type="clarification",
        name="ask_clarification",
        message=question,
        ui_schema=[TextUISchema(name="", text=question), *fields_ui],
        bottom_ui_schema=[ButtonUISchema(name="", text="제출")],
        context={"missing_fields": missing_fields},
    )
    response = interrupt(payload)
    if isinstance(response, dict):
        vals = response.get("values") or {}
        if len(missing_fields) == 1 and missing_fields[0] in vals:
            return str(vals[missing_fields[0]])
        return json.dumps(vals, ensure_ascii=False) if vals else response.get("message", "")
    return response if isinstance(response, str) else str(response)
