"""Custom middleware for the compliance agent."""

from __future__ import annotations

from typing import Any

from langchain.agents.middleware.types import AgentMiddleware, ModelRequest, ModelResponse
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

_REVIEW_COMPLETE_MARKER = "[심사 완료]"


def _trim_completed_review_messages(messages: list) -> list:
    """[심사 완료] 이전 검토 사이클의 ToolMessage와 tool_calls AI 메시지를 제거한다.

    검토 사이클이 끝난 뒤의 메시지 흐름:
      Human → AI(tool_calls) → Tool… → AI(검토 초안) → Human([심사 완료]) → Human("안녕")

    트리밍 후:
      Human → AI(검토 초안 텍스트만) → Human([심사 완료]) → Human("안녕")

    이렇게 하면 모델이 이전 사이클의 tool 결과(소재 본문, 검색 결과 등)를
    컨텍스트로 보지 않으므로 새 메시지에 검토 내용을 재출력하지 않는다.
    """
    # 가장 마지막 [심사 완료] 위치 탐색
    boundary = -1
    for i in range(len(messages) - 1, -1, -1):
        m = messages[i]
        if isinstance(m, HumanMessage) and _REVIEW_COMPLETE_MARKER in (
            m.content if isinstance(m.content, str) else ""
        ):
            boundary = i
            break

    if boundary == -1:
        return messages  # 완료된 사이클 없음

    filtered: list = []
    for m in messages[:boundary]:
        if isinstance(m, ToolMessage):
            # ToolMessage 전부 제거
            continue
        if isinstance(m, AIMessage) and m.tool_calls:
            # tool_calls 만 있고 텍스트가 없는 AI 메시지 → 드롭
            text = m.content if isinstance(m.content, str) else ""
            if not text.strip():
                continue
            # 텍스트는 남기되 tool_calls 제거 (고아 tool_calls 방지)
            filtered.append(m.model_copy(update={"tool_calls": [], "invalid_tool_calls": []}))
        else:
            filtered.append(m)

    return filtered + list(messages[boundary:])


class TrimCompletedReviewMiddleware(AgentMiddleware):
    """검토 사이클 완료 후 이전 ToolMessage를 모델 컨텍스트에서 제거하는 미들웨어."""

    @property
    def name(self) -> str:
        return "TrimCompletedReview"

    def wrap_model_call(
        self,
        request: ModelRequest,
        handler: Any,
    ) -> ModelResponse:
        trimmed = _trim_completed_review_messages(request.messages)
        return handler(request.override(messages=trimmed))

    async def awrap_model_call(
        self,
        request: ModelRequest,
        handler: Any,
    ) -> ModelResponse:
        trimmed = _trim_completed_review_messages(request.messages)
        return await handler(request.override(messages=trimmed))
