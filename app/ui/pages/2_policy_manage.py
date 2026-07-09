from __future__ import annotations

import uuid
from datetime import UTC, datetime

import streamlit as st

from app.ui.client import ingest_policy, list_policies
from app.ui.components.sidebar import render_sidebar

st.set_page_config(
    page_title="정책 관리",
    page_icon="📚",
    layout="wide",
)

render_sidebar()

st.title("정책 관리")
st.caption(
    "인덱싱된 정책을 조회하고, 마크다운 또는 텍스트를 업로드해 "
    "검색 지식을 보강할 수 있습니다. "
    "인덱싱 init 시 터미널에서 make ingest 명령어를 실행해 주세요."
)

st.divider()
st.subheader("인덱싱된 정책")
try:
    lp = list_policies()
    items = lp.get("items") or []
except Exception as exc:
    st.error(f"목록을 불러오지 못했습니다: {exc}")
    items = []

if items:
    st.dataframe(
        [
            {
                "policy_id": it.get("policy_id"),
                "title": it.get("title"),
                "category": it.get("category"),
                "chunk_count": it.get("chunk_count"),
                "created_at": it.get("created_at"),
            }
            for it in items
        ],
        use_container_width=True,
        hide_index=True,
    )
else:
    st.info("아직 등록된 정책이 없습니다. 아래에서 문서를 추가해 보세요.")

st.divider()
st.subheader("정책 추가")

tab_upload, tab_text = st.tabs(["파일 업로드", "텍스트 입력"])

with tab_upload:
    up = st.file_uploader("Markdown 또는 텍스트 파일", type=["md", "txt", "markdown"])
    title_u = st.text_input("문서 제목 (업로드)", key="ingest_title_u")
    pid_u = st.text_input(
        "policy_id (고유)",
        value=f"upload-{uuid.uuid4().hex[:8]}",
        key="ingest_pid_u",
    )
    cat_u = st.text_input("카테고리 (선택)", key="ingest_cat_u")
    if st.button("업로드 인덱싱", key="btn_ingest_upload"):
        if not up:
            st.warning("파일을 선택해 주세요.")
        elif not title_u.strip():
            st.warning("제목을 입력해 주세요.")
        else:
            raw = up.read()
            try:
                content = raw.decode("utf-8")
            except UnicodeDecodeError:
                content = raw.decode("cp949", errors="replace")
            try:
                with st.spinner("인덱싱 중…"):
                    res = ingest_policy(
                        policy_id=pid_u.strip(),
                        title=title_u.strip(),
                        content=content,
                        category=cat_u.strip() or None,
                    )
                st.success(
                    f"완료: {res.get('policy_id')} — 청크 {res.get('chunk_count')}개",
                )
                st.rerun()
            except Exception as exc:
                st.error(f"인덱싱 실패: {exc}")

with tab_text:
    title_t = st.text_input("문서 제목", key="ingest_title_t")
    pid_t = st.text_input(
        "policy_id (고유)",
        value=f"manual-{datetime.now(UTC).strftime('%Y%m%d%H%M%S')}",
        key="ingest_pid_t",
    )
    cat_t = st.text_input("카테고리 (선택)", key="ingest_cat_t")
    body = st.text_area("본문 (Markdown)", height=280, key="ingest_body_t")
    if st.button("텍스트 인덱싱", key="btn_ingest_text"):
        if not title_t.strip() or not body.strip():
            st.warning("제목과 본문을 입력해 주세요.")
        else:
            try:
                with st.spinner("인덱싱 중…"):
                    res = ingest_policy(
                        policy_id=pid_t.strip(),
                        title=title_t.strip(),
                        content=body,
                        category=cat_t.strip() or None,
                    )
                st.success(
                    f"완료: {res.get('policy_id')} — 청크 {res.get('chunk_count')}개",
                )
                st.rerun()
            except Exception as exc:
                st.error(f"인덱싱 실패: {exc}")

st.divider()
try:
    st.page_link("pages/1_review_chat.py", label="검토 채팅으로 돌아가기", icon="💬")
except Exception:
    st.markdown("[검토 채팅으로 돌아가기](pages/1_review_chat.py)")
