from __future__ import annotations

import os

import streamlit as st

from app.ui.client import get_api_base, get_metrics_summary


def render_sidebar_metrics() -> None:
    """누적 지표(총 검토 수, 지연, 근거 포함률, 결정 비율). API 실패 시 안내만 표시."""
    st.subheader("누적 지표")
    try:
        m = get_metrics_summary()
    except Exception as exc:
        st.caption(f"지표를 불러오지 못했습니다: {exc}")
        return

    st.metric("총 검토 수", f"{m.get('total_reviews', 0):,}")
    avg = m.get("avg_latency_ms")
    p95 = m.get("p95_latency_ms")
    if avg is not None:
        st.metric("평균 지연(ms)", f"{avg:,.0f}")
    if p95 is not None:
        st.metric("p95 지연(ms)", f"{p95:,.0f}")
    cite = m.get("citation_coverage_rate")
    if cite is not None:
        st.metric("근거 포함률", f"{cite * 100:.1f}%")
    ar, er, rr = m.get("approve_rate"), m.get("edit_rate"), m.get("reject_rate")
    if ar is not None and er is not None and rr is not None:
        st.caption("결정 비율 (승인 / 수정 / 반려)")
        st.write(
            f"{ar * 100:.1f}% / {er * 100:.1f}% / {rr * 100:.1f}%",
        )


def render_sidebar(*, show_nav: bool = True) -> None:
    """공통 사이드바: API 주소, 지표, 선택적 페이지 안내."""
    with st.sidebar:
        st.title("컴플라이언스 에이전트")
        st.session_state.setdefault(
            "sidebar_api_base",
            os.environ.get("API_BASE_URL", "http://127.0.0.1:8000"),
        )
        st.text_input(
            "API 베이스 URL",
            key="sidebar_api_base",
            help="http(s):// 포함 또는 생략 가능 (예: http://127.0.0.1:8000)",
        )
        raw = str(st.session_state.get("sidebar_api_base") or "").strip()
        os.environ["API_BASE_URL"] = raw
        resolved = get_api_base()
        if raw and resolved != raw.rstrip("/"):
            st.caption(f"요청에 사용: `{resolved}`")

        render_sidebar_metrics()

        if show_nav:
            st.divider()
            st.caption("페이지")
            try:
                st.page_link("pages/1_review_chat.py", label="검토 채팅", icon="💬")
                st.page_link("pages/2_policy_manage.py", label="정책 관리", icon="📚")
                st.page_link("pages/3_review_history.py", label="검토 이력", icon="📋")
                st.page_link("pages/4_rejected_embeddings.py", label="반려 임베딩", icon="🔍")
            except Exception:
                st.markdown("- [검토 채팅](pages/1_review_chat.py)")
                st.markdown("- [정책 관리](pages/2_policy_manage.py)")
                st.markdown("- [검토 이력](pages/3_review_history.py)")
                st.markdown("- [반려 임베딩](pages/4_rejected_embeddings.py)")
