from __future__ import annotations

import json
import uuid

import streamlit as st

from app.ui.client import stream_chat
from app.ui.components.hitl_renderer import render_hitl_form
from app.ui.components.sidebar import render_sidebar

st.set_page_config(
    page_title="검토 채팅",
    page_icon="💬",
    layout="wide",
)

render_sidebar()

st.title("검토 채팅")

if st.session_state.pop("resume_success_pending", False):
    st.success("결정이 반영되었습니다.", icon="✅")

if save_error := st.session_state.pop("save_error", None):
    st.error(f"저장 오류: {save_error}", icon="❌")

if "thread_id" not in st.session_state:
    st.session_state.thread_id = str(uuid.uuid4())
if "thread_id_input_key" not in st.session_state:
    st.session_state.thread_id_input_key = 0
if "chat_messages" not in st.session_state:
    st.session_state.chat_messages = []
if "hitl_payload" not in st.session_state:
    st.session_state.hitl_payload = None
if "resume_success_pending" not in st.session_state:
    st.session_state.resume_success_pending = False

# 4.1 소재 단건 검토 — 사용자 예시 발화
_EXAMPLE_SINGLE_REVIEW_PROMPTS: list[tuple[str, str]] = [
    (
        "AD-0001",
        "(AD-0001) 이 소재는 승인 가능한가요? 승인 불가라면 어떤 항목이 문제이며 "
        "근거 문서를 인용해 수정안을 제시해 주세요.",
    ),
    (
        "AD-0002",
        '(AD-0002) "수수료 0원" 문구는 어떤 조건/고지가 필요할까요? '
        "누락된 고지 문구를 제안하고 근거를 인용해 주세요.",
    ),
    (
        "AD-0003",
        "(AD-0003) 고지 문구가 비어있습니다. 어떤 필수 고지가 필요한지 "
        "제안해 주세요(근거 포함).",
    ),
    (
        "AD-0004",
        "(AD-0004) 리스크 고지가 포함되어 있는데도 추가로 필요한 고지가 있는지 "
        "점검해 주세요.",
    ),
    (
        "AD-0005",
        '(AD-0005) "확실한 자산 증식" 표현이 정책상 문제가 될 수 있는지 판단하고, '
        "더 안전한 대체 문구를 제안해 주세요.",
    ),
    (
        "AD-0006",
        "(AD-0006) 이벤트 안내 문구입니다. 필수 고지 또는 오해 소지를 줄이기 위해 "
        "어떤 문구를 추가해야 할까요?",
    ),
    (
        "AD-0007",
        '(AD-0007) "매일 이득" 문구가 포함된 소재를 검토해 주세요. '
        "어떤 리스크 플래그가 발생하며 수정 제안은 무엇인가요?",
    ),
    (
        "AD-0008",
        "(AD-0008) 리스크 고지가 일부만 있습니다. 보완이 필요한지 판단하고 "
        "표준 문구를 제안해 주세요.",
    ),
    (
        "AD-0009",
        '(AD-0009) "무료 체험" 표현이 오해를 만들 수 있는지 점검하고, '
        "필요한 조건 고지를 제안해 주세요.",
    ),
    (
        "AD-0010",
        '(AD-0010) "수익률 30% 달성"은 어떤 고지/근거가 필수인가요? '
        "과거 성과 문구 외에 추가가 필요한지 점검해 주세요.",
    ),
    (
        "AD-0011",
        '(AD-0011) "최고의 선택"은 과장 표현으로 분류될 수 있나요? '
        "리스크와 수정안을 제시해 주세요.",
    ),
    (
        "AD-0012",
        '(AD-0012) "안전하게 투자" 표현이 오해 소지가 있는지 판단하고, '
        "보완 문구를 제안해 주세요.",
    ),
]


def _format_decision_message(payload: dict) -> str:
    ptype = payload.get("type", "")
    vals = payload.get("values") or {}
    if ptype == "action_choice":
        act = payload.get("action") or vals.get("action", "")
        label = {"approve": "승인", "edit": "수정 반영", "reject": "반려"}.get(
            str(act).lower(), act
        )
        return f"심사 선택: **{label}**"
    if ptype in ("approve_form", "edit_form", "reject_form"):
        lines = [f"결정 제출 (`{ptype}`)"]
        if vals.get("reason"):
            lines.append(f"사유/메모: {vals['reason']}")
        if ptype == "edit_form" and (
            "body_text" in vals or "disclaimer_text" in vals
        ):
            edit_bits = {
                k: vals[k]
                for k in ("body_text", "disclaimer_text")
                if k in vals
            }
            lines.append(f"수정 필드: {json.dumps(edit_bits, ensure_ascii=False)}")
        if ptype == "reject_form" and vals.get("violation_type"):
            lines.append(f"위반 유형: {vals.get('violation_type')}")
        return "\n".join(lines)
    vals_legacy = vals if vals else payload
    lines = [f"결정: {vals_legacy.get('decision', ptype or '')}"]
    if vals_legacy.get("reason"):
        lines.append(f"사유: {vals_legacy['reason']}")
    if vals_legacy.get("final_text"):
        lines.append(
            f"수정 소재: {json.dumps(vals_legacy['final_text'], ensure_ascii=False)}"
        )
    if vals_legacy.get("rejection_detail"):
        lines.append(
            f"반려 상세: {json.dumps(vals_legacy['rejection_detail'], ensure_ascii=False)}"
        )
    return "\n".join(lines)


def _consume_stream(thread_id: str, message: str | None = None, *, resume_payload=None):
    """stream_chat을 소비하면서 hitl/token을 분류한다.

    Returns (buffer, hitl_data) via special __result__ tuple at the end.
    """
    hitl_data: dict | None = None
    tokens: list[str] = []

    for evt in stream_chat(thread_id, message, resume_payload=resume_payload):
        event_type = evt.get("event")
        if event_type in ("token", "chat_message"):
            chunk = evt.get("content", "")
            if chunk:
                tokens.append(chunk)
                yield chunk
        elif event_type == "hitl":
            hitl_data = {k: v for k, v in evt.items() if k != "event"}
        elif event_type in ("done", "chat_ended"):
            break

    buffer = "".join(tokens)
    yield ("__result__", buffer, hitl_data)


# ────────────────── 레이아웃 시작 ──────────────────

col_a, col_b = st.columns([3, 1])
with col_b:
    if st.button("새 스레드"):
        st.session_state.thread_id = str(uuid.uuid4())
        st.session_state.thread_id_input_key += 1
        st.session_state.chat_messages = []
        st.session_state.hitl_payload = None
        st.rerun()
with col_a:
    tid = st.text_input(
        "스레드 ID",
        value=st.session_state.thread_id,
        key=f"thread_id_field_{st.session_state.thread_id_input_key}",
    )
    st.session_state.thread_id = tid.strip() or st.session_state.thread_id

# ────────── 결정 제출 처리 (pending_resume → resume_payload로 재개) ──────────
_pending = st.session_state.get("pending_resume")
if _pending is not None:
    _hitl_backup = st.session_state.get("hitl_payload")
    try:
        new_hitl: dict | None = None
        save_error_msg: str | None = None
        with st.spinner("처리 중…"):
            for evt in stream_chat(
                st.session_state.thread_id,
                resume_payload=_pending,
            ):
                etype = evt.get("event")
                if etype == "hitl":
                    # 다음 HITL 단계 인터럽트 (예: 버튼 클릭 후 입력 폼)
                    new_hitl = {k: v for k, v in evt.items() if k != "event"}
                    break
                if etype == "decision_saved":
                    if evt.get("error"):
                        save_error_msg = evt["error"]
                    break
                if etype in ("done", "chat_ended"):
                    break

        decision_msg = _format_decision_message(_pending)
        st.session_state.chat_messages.append(
            {"role": "user", "content": decision_msg},
        )
        st.session_state.pop("pending_resume", None)

        if new_hitl:
            # 아직 HITL 흐름 중 — 다음 폼을 표시
            st.session_state.hitl_payload = new_hitl
        elif save_error_msg:
            st.session_state.hitl_payload = None
            st.session_state["save_error"] = save_error_msg
        else:
            st.session_state.hitl_payload = None
            st.session_state.resume_success_pending = True
    except Exception as exc:
        st.error(f"전송 실패: {exc}")
        st.session_state.pop("pending_resume", None)
        if _hitl_backup is not None:
            st.session_state.hitl_payload = _hitl_backup
    st.rerun()

# ────────── chat_input ──────────
is_interrupted = bool(st.session_state.hitl_payload)

hitl_type = ""
if st.session_state.hitl_payload:
    hitl_type = st.session_state.hitl_payload.get("type", "")

if hitl_type == "clarification":
    q = st.session_state.hitl_payload.get("message", "")
    user_msg = st.chat_input(f"에이전트 질문에 답변하세요: {q}")
elif not is_interrupted:
    user_msg = st.chat_input("메시지를 입력하세요 (예: 소재 AD-0001 검토 요청)")
else:
    user_msg = None

if user_msg:
    st.session_state.chat_messages.append(
        {"role": "user", "content": user_msg}
    )

# ────────── 히스토리 렌더링 ──────────
for msg in st.session_state.chat_messages:
    role = msg.get("role", "assistant")
    with st.chat_message(role):
        st.markdown(msg.get("content") or "")

# ────────── 사용자 메시지 스트리밍 처리 ──────────
if user_msg:
    is_clarification_reply = hitl_type == "clarification"

    if is_clarification_reply:
        resume = {"type": "clarification", "message": user_msg, "values": {}}
        ctx = st.session_state.hitl_payload.get("context") or {}
        for f in ctx.get("missing_fields") or []:
            resume["values"][f] = user_msg
        st.session_state.hitl_payload = None
        gen = _consume_stream(st.session_state.thread_id, resume_payload=resume)
    else:
        gen = _consume_stream(st.session_state.thread_id, user_msg)

    result_holder: list[tuple | None] = [None]

    with st.chat_message("assistant"):
        _loading = st.empty()
        _loading.markdown("⏳ *생각 중...*")
        _first_chunk = [True]

        try:

            def _token_gen():
                for item in gen:
                    if isinstance(item, tuple) and item[0] == "__result__":
                        result_holder[0] = item
                        return
                    if _first_chunk[0]:
                        _loading.empty()
                        _first_chunk[0] = False
                    yield item
                if _first_chunk[0]:
                    _loading.empty()

            buffer = st.write_stream(_token_gen)
        except Exception as exc:
            _loading.empty()
            buffer = f"(오류) {exc}"

    if isinstance(buffer, list):
        buffer = ""
    elif not isinstance(buffer, str):
        buffer = str(buffer) if buffer else ""

    rt = result_holder[0]
    hitl_data = rt[2] if rt else None

    if hitl_data:
        st.session_state.hitl_payload = hitl_data
        if hitl_data.get("type") == "clarification":
            st.session_state.chat_messages.append(
                {
                    "role": "assistant",
                    "content": hitl_data.get("message", "추가 정보가 필요합니다."),
                },
            )
        # action_choice / approve|edit|reject_form: 하단 HITL 컨테이너만 사용
    else:
        st.session_state.hitl_payload = None
        st.session_state.chat_messages.append(
            {"role": "assistant", "content": buffer or "(응답 없음)"},
        )

# ────────── HITL 인터럽트 대기 UI ──────────
if st.session_state.hitl_payload:
    hp = st.session_state.hitl_payload
    hp_type = hp.get("type", "")

    if hp_type == "clarification":
        st.info(
            f"에이전트가 추가 정보를 요청합니다: **{hp.get('message', '')}**"
        )
    else:
        with st.container(border=True):
            st.caption("검토 초안 · 심사자 결정")
            render_hitl_form(hp)

# ────────── 예시 발화 (chat_input 바로 위, sticky) ──────────
st.markdown(
    """
    <style>
    div[data-testid="stExpander"]:last-of-type {
        position: sticky;
        bottom: 0;
        background-color: var(--background-color);
        z-index: 100;
        border-top: 1px solid rgba(128,128,128,0.2);
    }
    </style>
    """,
    unsafe_allow_html=True,
)
with st.expander("4.1 소재 단건 검토(승인/수정/반려 판단) — 예시 발화", expanded=False):
    st.caption("아래 문장을 복사해 하단 채팅 입력란에 붙여 넣어 사용할 수 있습니다.")
    with st.container(height=350):
        for cid, text in _EXAMPLE_SINGLE_REVIEW_PROMPTS:
            st.markdown(f"**{cid}**")
            st.code(text, language=None)
