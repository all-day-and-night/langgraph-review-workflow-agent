from __future__ import annotations

from langchain_core.tools import tool

from app.services.retrieval_service import (
    policy_hits_to_citation_dicts,
    rejection_hits_to_dicts,
    search_policy_chunks,
)
from app.services.retrieval_service import (
    search_rejection_cases as _search_rejection_cases,  # noqa: PLC0414
)


@tool(parse_docstring=True)
async def search_policy_docs(query: str) -> list[dict]:
    """정책 문서에서 관련 내용을 벡터 검색합니다.

    Args:
        query: 검색할 광고 소재 문구 또는 키워드
    """
    hits = await search_policy_chunks(query, top_k=5)
    return policy_hits_to_citation_dicts(hits)


@tool(parse_docstring=True)
async def search_rejection_cases(query: str) -> list[dict]:
    """과거 반려 사례에서 유사 케이스를 검색합니다.

    소재 심사 시 search_policy_docs와 함께 submit_review_draft 이전에
    반드시 호출하여 유사 반려를 확인합니다. 저장된 사례가 없으면 빈 리스트를 반환합니다.

    Args:
        query: 검색할 광고 소재 문구 또는 키워드 (정책 검색과 동일한 소재 중심 쿼리 권장)
    """
    hits = await _search_rejection_cases(query, top_k=3)
    return rejection_hits_to_dicts(hits)
