from __future__ import annotations

import json
import logging
from collections.abc import AsyncIterator

from fastapi import APIRouter
from langchain_core.messages import HumanMessage
from langchain_core.runnables import RunnableConfig
from langgraph.types import Command
from sse_starlette.event import JSONServerSentEvent
from sse_starlette.sse import EventSourceResponse

from app.core.constants.event import EventType
from app.core.graph_runtime import get_review_graph
from app.schemas.chat import ChatRequest
from app.schemas.sse import InfoResponse
from app.services.chat_logging import summarize_resume_payload, truncate_for_log
from app.services.graph_chat import create_event_stream

router = APIRouter()
logger = logging.getLogger("app.agent.chat")


async def _has_pending_interrupt(thread_id: str) -> bool:
    agent = get_review_graph()
    state = await agent.aget_state({"configurable": {"thread_id": thread_id}})
    next_nodes = state.next if state else ()
    return bool(next_nodes)


async def _sse_generator(
    thread_id: str,
    *,
    message: str | None,
    resume_payload: object | None,
) -> AsyncIterator[JSONServerSentEvent]:
    agent = get_review_graph()
    config: RunnableConfig = {"configurable": {"thread_id": thread_id}}

    yield JSONServerSentEvent(
        event=EventType.CHAT_STARTED.value,
        data=InfoResponse(thread_id=thread_id).model_dump(),
    )

    if resume_payload is not None:
        graph_input: object = Command(resume=resume_payload)
        logger.info(
            "agent_input thread_id=%s kind=resume %s",
            thread_id,
            summarize_resume_payload(resume_payload),
        )
    elif message and await _has_pending_interrupt(thread_id):
        graph_input = Command(resume=message)
        logger.info(
            "agent_input thread_id=%s kind=resume_pending_interrupt message=%s",
            thread_id,
            truncate_for_log(message),
        )
    elif message:
        graph_input = {"messages": [HumanMessage(content=message)]}
        logger.info(
            "agent_input thread_id=%s kind=user_message message=%s",
            thread_id,
            truncate_for_log(message),
        )
    else:
        err = json.dumps({"message": "message or resume_payload required"})
        yield JSONServerSentEvent(event=EventType.CHAT_ERROR.value, data={"detail": err})
        yield JSONServerSentEvent(
            event=EventType.CHAT_ENDED.value,
            data=InfoResponse(status="error", thread_id=thread_id).model_dump(),
        )
        return

    try:
        async for sse in create_event_stream(
            agent,
            graph_input,
            config,
            thread_id=thread_id,
        ):
            yield sse
    except Exception as exc:
        logger.exception("agent_stream_failed thread_id=%s", thread_id)
        yield JSONServerSentEvent(
            event=EventType.CHAT_ERROR.value,
            data={"message": str(exc)},
        )


@router.post("/chat/stream")
async def chat_stream(body: ChatRequest) -> EventSourceResponse:
    return EventSourceResponse(
        _sse_generator(
            body.thread_id,
            message=body.message,
            resume_payload=body.resume_payload,
        ),
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
