from __future__ import annotations

import os

import streamlit as st

from app.ui.components.sidebar import render_sidebar

st.set_page_config(
    page_title="컴플라이언스 에이전트",
    page_icon="📋",
    layout="wide",
)

render_sidebar()

st.title("광고 컴플라이언스 에이전트")
st.markdown(
    "소재 검토(대화형), 정책 인덱싱, 누적 지표를 한 곳에서 사용할 수 있습니다. "
    "API 서버(`make api` 또는 uvicorn)가 실행 중이어야 합니다.",
)

st.info(
    f"기본 API 주소: `{os.environ.get('API_BASE_URL', 'http://127.0.0.1:8000')}` — "
    "사이드바에서 변경할 수 있습니다.",
)

try:
    c1, c2 = st.columns(2)
    with c1:
        st.page_link("pages/1_review_chat.py", label="검토 채팅 열기", icon="💬")
    with c2:
        st.page_link("pages/2_policy_manage.py", label="정책 관리 열기", icon="📚")
except Exception:
    st.markdown("- [검토 채팅](pages/1_review_chat.py)")
    st.markdown("- [정책 관리](pages/2_policy_manage.py)")
