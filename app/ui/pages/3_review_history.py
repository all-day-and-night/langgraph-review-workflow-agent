from __future__ import annotations

import pandas as pd
import streamlit as st

from app.ui.client import get_review_detail, list_review_decisions
from app.ui.components.sidebar import render_sidebar

st.set_page_config(page_title="검토 이력", page_icon="📋", layout="wide")
render_sidebar()

st.title("📋 검토 이력")
st.caption("승인 / 수정 / 반려 결정 내역을 조회합니다.")

# ── 필터 ──────────────────────────────────────────────────────────────────────
with st.container(border=True):
    col1, col2, col3 = st.columns([1, 1, 1])
    with col1:
        dt_options = ["전체", "approve", "edit", "reject"]
        selected_dt = st.selectbox("결정 유형", dt_options, index=0)
    with col2:
        date_from = st.date_input("시작 날짜", value=None, format="YYYY-MM-DD")
    with col3:
        date_to = st.date_input("종료 날짜", value=None, format="YYYY-MM-DD")

dt_filter = None if selected_dt == "전체" else selected_dt
date_from_str = date_from.isoformat() if date_from else None
date_to_str = date_to.isoformat() if date_to else None

# ── 목록 ──────────────────────────────────────────────────────────────────────
try:
    resp = list_review_decisions(
        decision_type=dt_filter,
        date_from=date_from_str,
        date_to=date_to_str,
        limit=200,
    )
except Exception as exc:
    st.error(f"목록을 불러오지 못했습니다: {exc}")
    st.stop()

items = resp.get("items", [])
total = resp.get("total", 0)

st.markdown(f"**총 {total:,}건**")

if not items:
    st.info("해당 조건에 맞는 이력이 없습니다.")
    st.stop()

_LABEL = {"approve": "✅ 승인", "edit": "✏️ 수정", "reject": "❌ 반려"}

df = pd.DataFrame([
    {
        "ID": it["id"],
        "Review ID": it["review_id"],
        "소재 ID": it["creative_id"],
        "결정": _LABEL.get(it["decision_type"], it["decision_type"]),
        "사유": (it["reason"] or "")[:60],
        "결정자": it["decided_by"] or "-",
        "결정 시각": it["decided_at"],
    }
    for it in items
])

selection = st.dataframe(
    df,
    use_container_width=True,
    hide_index=True,
    on_select="rerun",
    selection_mode="single-row",
)

# ── 상세 ──────────────────────────────────────────────────────────────────────
selected_rows = selection.selection.get("rows", [])
if not selected_rows:
    st.info("행을 선택하면 상세 정보를 볼 수 있습니다.")
    st.stop()

selected_item = items[selected_rows[0]]
review_id = selected_item["review_id"]

try:
    detail = get_review_detail(review_id)
except Exception as exc:
    st.error(f"상세 정보를 불러오지 못했습니다: {exc}")
    st.stop()

st.divider()
st.subheader(f"검토 상세 — Review #{review_id} / 소재 {detail['creative_id']}")

# 요약 지표
m1, m2, m3 = st.columns(3)
m1.metric("위험 점수", detail.get("risk_score") if detail.get("risk_score") is not None else "-")
m2.metric("근거 충분성", detail.get("evidence_sufficiency") or "-")
m3.metric("결정 수", len(detail.get("decisions", [])))

if detail.get("draft_summary"):
    with st.expander("AI 초안 요약"):
        st.write(detail["draft_summary"])

tab_risk, tab_cite, tab_fix = st.tabs(["위험 플래그", "인용 근거", "수정 제안"])
with tab_risk:
    if detail.get("risk_flags"):
        st.json(detail["risk_flags"])
    else:
        st.caption("없음")
with tab_cite:
    if detail.get("citations"):
        st.json(detail["citations"])
    else:
        st.caption("없음")
with tab_fix:
    if detail.get("suggested_fixes"):
        st.json(detail["suggested_fixes"])
    else:
        st.caption("없음")

st.subheader("결정 내역")
for dec in detail.get("decisions", []):
    badge = _LABEL.get(dec["decision_type"], dec["decision_type"])
    with st.container(border=True):
        head_col, meta_col = st.columns([2, 3])
        with head_col:
            st.markdown(f"### {badge}")
        with meta_col:
            st.caption(f"결정자: **{dec.get('decided_by') or '-'}** · {dec.get('decided_at', '')}")

        if dec.get("reason"):
            st.markdown(f"**사유:** {dec['reason']}")

        if dec["decision_type"] == "edit" and dec.get("final_text"):
            with st.expander("수정 내용 (final_text)"):
                st.json(dec["final_text"])

        if dec["decision_type"] == "reject":
            rcs = dec.get("rejection_cases", [])
            if rcs:
                with st.expander(f"반려 상세 ({len(rcs)}건)"):
                    for rc in rcs:
                        st.markdown(f"**위반 유형:** {rc['violation_type']}")
                        if rc.get("policy_refs"):
                            st.markdown(f"**정책 참조:** {', '.join(rc['policy_refs'])}")
                        if rc.get("evidence_snippet"):
                            st.text_area("근거 발췌", rc["evidence_snippet"], disabled=True, height=80, key=f"ev_{rc['id']}")
                        if rc.get("suggested_fix"):
                            st.text_area("수정 제안", rc["suggested_fix"], disabled=True, height=60, key=f"sf_{rc['id']}")
                        st.divider()
