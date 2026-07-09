"""HITL UI Schema 기반 동적 Streamlit 렌더러.

에이전트가 interrupt payload에 담아 보낸 ui_schema / bottom_ui_schema를
Streamlit 위젯으로 변환하고, 사용자 입력을 수집하여 HumanInTheLoopAnswer 형태로 반환한다.

review_decision 폼 필드 구성(반려/수정 등)은 app.agents.tools.submit_review_draft가 결정한다.
"""
from __future__ import annotations

from typing import Any

import streamlit as st


def _widget_key(hitl_name: str, field_name: str, idx: int) -> str:
    return f"hitl__{hitl_name}__{field_name or idx}"


def render_hitl_form(
    hitl_payload: dict[str, Any],
) -> None:
    """hitl_payload(dict)를 읽어 Streamlit 위젯을 렌더링한다.

    - action_choice 타입: 3개 독립 버튼 (st.form 미사용)
    - 그 외: st.form 기반 입력 폼
    """
    hitl_type: str = hitl_payload.get("type", "")

    if hitl_type == "action_choice":
        _render_action_choice(hitl_payload)
        return

    hitl_name: str = hitl_payload.get("name", hitl_type)
    message: str | None = hitl_payload.get("message")
    ui_schema: list[dict] = hitl_payload.get("ui_schema") or []
    bottom_ui_schema: list[dict] = hitl_payload.get("bottom_ui_schema") or []
    context: dict = hitl_payload.get("context") or {}

    # 폼 타입에서도 초안 요약을 접을 수 있게 표시
    if hitl_type in ("approve_form", "edit_form", "reject_form"):
        draft = context.get("draft") or {}
        if draft:
            with st.expander("검토 초안 요약 보기", expanded=False):
                _render_review_context({"draft": draft})

    form_id = f"hitl_form__{hitl_name}"
    with st.form(form_id, clear_on_submit=False):
        if message:
            st.info(message)

        _render_schema_list(ui_schema, hitl_name)
        st.markdown("---")
        _render_schema_list(bottom_ui_schema, hitl_name, is_bottom=True)

        label_map = {
            "approve_form": "승인 제출",
            "edit_form": "수정 반영 제출",
            "reject_form": "반려 제출",
        }
        btn_label = label_map.get(hitl_type, "제출")
        submitted = st.form_submit_button(btn_label, type="primary")

    if submitted:
        values = _collect_values(ui_schema, hitl_name)
        answer: dict[str, Any] = {"type": hitl_type, "message": "", "values": values}
        st.session_state["pending_resume"] = answer
        # action_choice 버튼과 동일: 다음 실행에서 페이지 상단 pending_resume 처리가 돈다.
        st.rerun()


def _render_action_choice(hitl_payload: dict[str, Any]) -> None:
    """action_choice 타입: 초안 요약 표시 후 3개 독립 버튼을 렌더링한다."""
    context: dict = hitl_payload.get("context") or {}
    draft: dict = context.get("draft") or {}
    message: str | None = hitl_payload.get("message")

    if draft:
        _render_review_context({"draft": draft})

    if message:
        st.info(message)

    col1, col2, col3 = st.columns(3)
    with col1:
        if st.button(
            "✅ 승인", use_container_width=True, type="primary", key="btn_action_approve"
        ):
            st.session_state["pending_resume"] = {
                "type": "action_choice",
                "action": "approve",
                "values": {"action": "approve"},
            }
            st.rerun()
    with col2:
        if st.button(
            "✏️ 수정 반영", use_container_width=True, key="btn_action_edit"
        ):
            st.session_state["pending_resume"] = {
                "type": "action_choice",
                "action": "edit",
                "values": {"action": "edit"},
            }
            st.rerun()
    with col3:
        if st.button(
            "❌ 반려", use_container_width=True, key="btn_action_reject"
        ):
            st.session_state["pending_resume"] = {
                "type": "action_choice",
                "action": "reject",
                "values": {"action": "reject"},
            }
            st.rerun()


def _render_review_context(context: dict[str, Any]) -> None:
    """review_decision 전용: 에이전트 초안 요약 표시."""
    draft: dict = context.get("draft") or {}
    if not draft:
        return

    cid = draft.get("creative_id")
    if cid:
        st.caption(f"소재 ID: `{cid}`")

    summary = draft.get("draft_summary")
    if summary:
        st.markdown("#### 검토 요약")
        st.markdown(summary)

    risk_score = draft.get("risk_score")
    risk_tier = draft.get("risk_tier")
    if risk_score is not None or risk_tier:
        _tier_ko = {"low": "저위험", "middle": "중간", "high": "고위험"}
        tier_label = _tier_ko.get(str(risk_tier), str(risk_tier) if risk_tier else "—")
        st.markdown("#### 위험도")
        st.markdown(
            f"- **점수:** `{risk_score if risk_score is not None else '—'}` / 100\n"
            f"- **등급:** `{risk_tier or '—'}` ({tier_label})"
        )

    flags = draft.get("risk_flags") or []
    if flags:
        st.markdown("#### 위험 플래그")
        st.dataframe(
            [
                {
                    "유형": f.get("type", ""),
                    "심각도": f.get("severity", ""),
                    "사유": f.get("reason", ""),
                }
                for f in flags
                if isinstance(f, dict)
            ],
            use_container_width=True,
            hide_index=True,
        )

    cites = draft.get("citations") or []
    if cites:
        st.markdown("#### 인용 근거")
        st.dataframe(
            [
                {
                    "문서": c.get("doc_id", ""),
                    "점수": f"{float(c.get('score', 0)):.3f}",
                    "발췌": (c.get("snippet") or "")[:500],
                }
                for c in cites
                if isinstance(c, dict)
            ],
            use_container_width=True,
            hide_index=True,
        )

    fixes = draft.get("suggested_fixes") or []
    if fixes:
        st.markdown("#### 수정 제안")
        for i, fx in enumerate(fixes, 1):
            if not isinstance(fx, dict):
                continue
            with st.expander(f"제안 {i}: {(fx.get('before') or '')[:40]}..."):
                st.markdown(f"**변경 전:** {fx.get('before', '')}")
                st.markdown(f"**변경 후:** {fx.get('after', '')}")
                st.caption(f"이유: {fx.get('why', '')}")

    missing = draft.get("missing_disclosures") or []
    if missing:
        st.markdown("#### 누락된 필수 고지")
        for m in missing:
            if str(m).strip():
                st.error(f"필수 고지 누락: {m}", icon="🚨")

    rec = draft.get("recommended_action")
    if rec:
        color_map = {"approve": "green", "edit": "orange", "reject": "red"}
        label_map = {
            "approve": "승인 권장",
            "edit": "수정 후 승인 권장",
            "reject": "반려 권장",
        }
        color = color_map.get(rec, "gray")
        label = label_map.get(rec, rec)
        st.markdown(
            f'<span style="color:{color};font-weight:bold;font-size:1.1em">'
            f"에이전트 권장: {label}</span>",
            unsafe_allow_html=True,
        )

    evidence_warn = draft.get("evidence_warning")
    suff = draft.get("evidence_sufficiency")
    if suff == "insufficient":
        if evidence_warn:
            st.warning(f"근거 불충분: {evidence_warn}", icon="⚠️")
        st.info(
            "**정책 보강이 필요할 수 있습니다.** 왼쪽 사이드바의 **정책 관리** 페이지에서 "
            "정책을 추가한 뒤, 인덱싱이 반영되면 동일 소재로 다시 검토해 주세요.",
            icon="📚",
        )
        try:
            st.page_link(
                "pages/2_policy_manage.py",
                label="정책 관리 페이지로 이동",
                icon="📚",
            )
        except Exception:
            st.caption("메뉴에서 **정책 관리** 페이지를 여세요.")

    st.markdown("---")


def _render_schema_list(
    schema_list: list[dict],
    hitl_name: str,
    *,
    is_bottom: bool = False,
) -> None:
    for idx, comp in enumerate(schema_list):
        _render_component(comp, hitl_name, idx, is_bottom=is_bottom)


def _render_component(
    comp: dict[str, Any],
    hitl_name: str,
    idx: int,
    *,
    is_bottom: bool = False,
) -> None:
    ui_type = comp.get("ui_type", "")
    name = comp.get("name", "")
    key = _widget_key(hitl_name, name, idx)

    if ui_type == "divide":
        st.divider()
    elif ui_type == "linebreak":
        st.markdown("")
    elif ui_type == "label":
        st.markdown(f"**{comp.get('text', '')}**")
    elif ui_type == "text":
        st.markdown(comp.get("text", ""))
    elif ui_type == "input":
        st.text_input(
            name or f"input_{idx}",
            value=comp.get("default", ""),
            placeholder=comp.get("placeholder", ""),
            disabled=comp.get("disabled", False),
            key=key,
        )
    elif ui_type == "textarea":
        st.text_area(
            name or f"textarea_{idx}",
            value=comp.get("default", ""),
            placeholder=comp.get("placeholder", ""),
            height=comp.get("height", 120),
            disabled=comp.get("disabled", False),
            key=key,
        )
    elif ui_type == "checkbox":
        st.checkbox(
            comp.get("text", name),
            value=comp.get("checked", False),
            disabled=comp.get("disabled", False),
            key=key,
        )
    elif ui_type == "checkbox-group":
        items = comp.get("items") or []
        for ci, item in enumerate(items):
            item_key = _widget_key(hitl_name, item.get("name", f"{name}_{ci}"), ci)
            st.checkbox(
                item.get("text", ""),
                value=item.get("checked", False),
                disabled=item.get("disabled", False),
                key=item_key,
            )
    elif ui_type == "radio":
        options = comp.get("options") or []
        labels_map: dict[str, str] = comp.get("labels") or {}
        selected = comp.get("selected")
        sel_index = options.index(selected) if selected and selected in options else 0
        st.radio(
            name or f"radio_{idx}",
            options=options,
            index=sel_index,
            format_func=lambda x, lm=labels_map: lm.get(x, x),
            horizontal=True,
            disabled=comp.get("disabled", False),
            key=key,
        )
    elif ui_type == "select":
        options = comp.get("options") or []
        labels_map = comp.get("labels") or {}
        selected = comp.get("selected")
        sel_index = options.index(selected) if selected and selected in options else 0
        st.selectbox(
            name or f"select_{idx}",
            options=options,
            index=sel_index,
            format_func=lambda x, lm=labels_map: lm.get(x, x),
            disabled=comp.get("disabled", False),
            key=key,
        )
    elif ui_type == "json-editor":
        st.text_area(
            name or f"json_{idx}",
            value=comp.get("default", "{}"),
            height=comp.get("height", 220),
            disabled=comp.get("disabled", False),
            key=key,
        )
    elif ui_type == "dataframe":
        rows = comp.get("rows") or []
        if rows:
            st.dataframe(rows, use_container_width=True, hide_index=True)
    elif ui_type == "expander":
        with st.expander(comp.get("title", ""), expanded=comp.get("expanded", False)):
            st.markdown(comp.get("content", ""))
    elif ui_type == "button" and is_bottom:
        pass  # 제출 버튼은 render_hitl_form에서 별도 처리


def _collect_values(
    schema_list: list[dict],
    hitl_name: str,
) -> dict[str, Any]:
    """ui_schema에서 name이 있는 입력 컴포넌트의 현재 값을 수집한다."""
    values: dict[str, Any] = {}
    for idx, comp in enumerate(schema_list):
        name = comp.get("name", "")
        if not name:
            continue
        ui_type = comp.get("ui_type", "")
        if ui_type in ("label", "text", "divide", "linebreak", "dataframe", "expander"):
            continue
        key = _widget_key(hitl_name, name, idx)
        if key in st.session_state:
            values[name] = st.session_state[key]

        if ui_type == "checkbox-group":
            items = comp.get("items") or []
            group_vals = {}
            for ci, item in enumerate(items):
                iname = item.get("name", f"{name}_{ci}")
                ikey = _widget_key(hitl_name, iname, ci)
                group_vals[iname] = (
                    st.session_state[ikey] if ikey in st.session_state else False
                )
            values[name] = group_vals
    return values
