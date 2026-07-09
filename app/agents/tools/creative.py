from __future__ import annotations

from langchain_core.tools import tool

from app.services.creative_service import get_creative_payload_by_id


@tool(parse_docstring=True)
async def load_creative(creative_id: str) -> dict:
    """광고 소재를 DB에서 로드합니다.

    Args:
        creative_id: 광고 소재 ID (예: AD-0001)
    """
    payload = await get_creative_payload_by_id(creative_id)
    if payload is None:
        return {"error": f"소재를 찾을 수 없습니다: {creative_id}"}
    return payload if isinstance(payload, dict) else {"raw": payload}
