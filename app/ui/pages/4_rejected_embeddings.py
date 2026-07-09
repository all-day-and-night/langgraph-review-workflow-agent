from __future__ import annotations

import pandas as pd
import streamlit as st

from app.ui.client import list_rejection_cases, search_rejection_cases_api
from app.ui.components.sidebar import render_sidebar

st.set_page_config(page_title="반려 임베딩", page_icon="🔍", layout="wide")
render_sidebar()

st.title("🔍 반려 임베딩")
st.caption("반려 처리되어 임베딩된 위반 사례를 조회하고 유사도 검색합니다.")

tab_list, tab_search = st.tabs(["전체 목록", "유사도 검색"])

# ── Tab 1: 전체 목록 ──────────────────────────────────────────────────────────
with tab_list:
    try:
        resp = list_rejection_cases(limit=200)
    except Exception as exc:
        st.error(f"목록을 불러오지 못했습니다: {exc}")
        st.stop()

    items = resp.get("items", [])
    total = resp.get("total", 0)

    st.markdown(f"**총 {total:,}건** (최대 200건 표시)")

    if not items:
        st.info("반려 임베딩 데이터가 없습니다.")
    else:
        df = pd.DataFrame([
            {
                "ID": it["id"],
                "Decision ID": it["decision_id"],
                "위반 유형": it["violation_type"],
                "정책 참조": ", ".join(it["policy_refs"]) if it.get("policy_refs") else "-",
                "생성 시각": it["created_at"],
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

        selected_rows = selection.selection.get("rows", [])
        if selected_rows:
            rc = items[selected_rows[0]]
            st.divider()
            st.subheader(f"반려 상세 — Case #{rc['id']}")
            st.markdown(f"**위반 유형:** {rc['violation_type']}")
            if rc.get("policy_refs"):
                st.markdown(f"**정책 참조:** {', '.join(rc['policy_refs'])}")
            c1, c2 = st.columns(2)
            with c1:
                st.text_area(
                    "근거 발췌 (evidence_snippet)",
                    rc.get("evidence_snippet") or "",
                    disabled=True,
                    height=150,
                )
            with c2:
                st.text_area(
                    "수정 제안 (suggested_fix)",
                    rc.get("suggested_fix") or "",
                    disabled=True,
                    height=150,
                )
            if rc.get("embedding_text"):
                with st.expander("임베딩 텍스트 (실제 벡터화된 내용)"):
                    st.code(rc["embedding_text"], language=None)

# ── Tab 2: 유사도 검색 ────────────────────────────────────────────────────────
with tab_search:
    with st.form("rejection_search_form"):
        q = st.text_input("검색어", placeholder="예: 과장 표현, 수익 보장")
        top_k = st.slider("결과 수 (top_k)", min_value=1, max_value=20, value=10)
        submitted = st.form_submit_button("검색", use_container_width=True)

    if submitted:
        if not q.strip():
            st.warning("검색어를 입력하세요.")
        else:
            try:
                result = search_rejection_cases_api(q.strip(), top_k=top_k)
            except Exception as exc:
                st.error(f"검색 중 오류가 발생했습니다: {exc}")
                result = None

            if result is not None:
                hits = result.get("hits", [])
                if not hits:
                    st.info("유사한 반려 사례를 찾지 못했습니다.")
                else:
                    st.markdown(f"**{len(hits)}건** 검색 결과")
                    for i, hit in enumerate(hits, 1):
                        score_pct = f"{hit['score'] * 100:.1f}%"
                        with st.container(border=True):
                            h_col, s_col = st.columns([3, 1])
                            with h_col:
                                st.markdown(f"**{i}. {hit['violation_type']}**")
                                if hit.get("policy_refs"):
                                    st.caption(f"정책 참조: {', '.join(hit['policy_refs'])}")
                            with s_col:
                                st.metric("유사도", score_pct)
                            if hit.get("evidence_snippet"):
                                st.text_area(
                                    "근거 발췌",
                                    hit["evidence_snippet"],
                                    disabled=True,
                                    height=80,
                                    key=f"s_ev_{i}",
                                )
                            if hit.get("suggested_fix"):
                                st.text_area(
                                    "수정 제안",
                                    hit["suggested_fix"],
                                    disabled=True,
                                    height=60,
                                    key=f"s_sf_{i}",
                                )
