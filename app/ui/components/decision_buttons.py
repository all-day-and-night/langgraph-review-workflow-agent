from __future__ import annotations

import json
from typing import Any

import streamlit as st

# 과제 README 예시에 맞춘 위반 유형
VIOLATION_PRESETS = [
    "과장표현",
    "수익보장 오해",
    "필수고지 누락",
    "리스크고지 부족",
    "기타",
]

_RISK_TIER_KO = {"low": "저위험", "middle": "중간", "high": "고위험"}

_SEVERITY_ORDER = {"high": 3, "medium": 2, "low": 1}


def _suggested_policy_refs(data: dict[str, Any]) -> str:
    cites = data.get("citations") or []
    seen: list[str] = []
    for c in cites:
        if isinstance(c, dict) and c.get("doc_id") is not None:
            s = str(c["doc_id"]).strip()
            if s and s not in seen:
                seen.append(s)
    return ", ".join(seen)


def _top_risk_flag(data: dict[str, Any]) -> dict[str, str]:
    flags = data.get("risk_flags") or []
    best: dict[str, str] = {}
    best_rank = -1
    for f in flags:
        if not isinstance(f, dict):
            continue
        rank = _SEVERITY_ORDER.get(str(f.get("severity", "")).lower(), 0)
        if rank > best_rank:
            best_rank = rank
            best = f
    return best


def _top_citation(data: dict[str, Any]) -> dict[str, Any]:
    cites = data.get("citations") or []
    best: dict[str, Any] = {}
    best_score = -1.0
    for c in cites:
        if not isinstance(c, dict):
            continue
        try:
            score = float(c.get("score", 0))
        except (TypeError, ValueError):
            score = 0.0
        if score > best_score:
            best_score = score
            best = c
    return best


def _first_fix(data: dict[str, Any]) -> dict[str, str]:
    fixes = data.get("suggested_fixes") or []
    for fx in fixes:
        if isinstance(fx, dict):
            return fx
    return {}


def _build_reject_reason_template(data: dict[str, Any]) -> str:
    flag = _top_risk_flag(data)
    cite = _top_citation(data)
    fix = _first_fix(data)
    lines: list[str] = []
    if cite:
        snippet_short = (str(cite.get("snippet") or ""))[:80]
        lines.append(f"[근거] {cite.get('doc_id', '—')}: {snippet_short}")
    if flag:
        sev = flag.get("severity", "")
        lines.append(f"[리스크] {flag.get('type', '')} ({sev}): {flag.get('reason', '')}")
    if fix:
        lines.append(f"[수정 요구] {fix.get('after', '') or fix.get('why', '')}")
    return "\n".join(lines) if lines else ""


def _build_edit_reason_template(data: dict[str, Any]) -> str:
    fix = _first_fix(data)
    cite = _top_citation(data)
    lines: list[str] = []
    if fix:
        lines.append(f"[수정 전] {fix.get('before', '')}")
        lines.append(f"[수정 후] {fix.get('after', '')}")
    if cite:
        lines.append(f"[근거] {cite.get('doc_id', '')}: {fix.get('why', '') or ''}")
    lines.append("[잔여 리스크] 없음")
    return "\n".join(lines)


def render_review_draft_summary(data: dict[str, Any], review_draft: dict[str, Any] | None) -> None:
    """인터럽트 페이로드와 review_draft를 구조화해 표시."""
    suff = data.get("evidence_sufficiency")
    if suff is None and isinstance(review_draft, dict):
        suff = review_draft.get("evidence_sufficiency")

    if suff == "insufficient":
        st.warning(
            "근거 부족: 정책 문서가 충분히 매칭되지 않았습니다. "
            "**정책 관리** 페이지에서 정책을 추가한 뒤, 인덱싱 후 동일 소재로 다시 검토해 주세요.",
        )
        try:
            st.page_link(
                "pages/2_policy_manage.py",
                label="정책 관리 페이지에서 정책 추가하기",
                icon="📚",
            )
        except Exception:
            st.caption("사이드바 메뉴 **정책 관리**에서 정책을 추가할 수 있습니다.")

    warn = data.get("evidence_warning")
    if warn:
        st.info(warn)

    cid = data.get("creative_id")
    if cid is None and isinstance(review_draft, dict):
        cid = review_draft.get("creative_id")
    body = data.get("body_text")
    if body is None and isinstance(review_draft, dict):
        body = review_draft.get("body_text")
    disc = data.get("disclaimer_text")
    if disc is None and isinstance(review_draft, dict):
        disc = review_draft.get("disclaimer_text")
    if cid or body or disc is not None:
        st.markdown("#### 검토 대상 소재")
        if cid:
            st.caption(f"소재 ID: `{cid}`")
        if body:
            st.caption("본문 (body_text)")
            st.text_area(
                "body_text_preview",
                value=str(body),
                height=180,
                disabled=True,
                key="review_draft_body_text",
            )
        st.caption("고지 문구 (disclaimer_text)")
        st.text_area(
            "disclaimer_text_preview",
            value=str(disc) if disc else "(없음)",
            height=100,
            disabled=True,
            key="review_draft_disclaimer_text",
        )

    st.markdown("#### 검토 요약")
    ds = None
    if isinstance(review_draft, dict):
        ds = review_draft.get("draft_summary")
    if not ds:
        ds = data.get("draft_summary")
    if ds:
        st.markdown(ds)

    rs = data.get("risk_score")
    if rs is None and isinstance(review_draft, dict):
        rs = review_draft.get("risk_score")
    rt = data.get("risk_tier")
    if rt is None and isinstance(review_draft, dict):
        rt = review_draft.get("risk_tier")
    st.markdown("#### 위험도")
    if rs is not None or rt:
        tier_ko = _RISK_TIER_KO.get(str(rt), str(rt) if rt else "—")
        st.markdown(
            f"- **점수:** `{rs if rs is not None else '—'}` / 100  \n"
            f"- **등급:** `{rt or '—'}` ({tier_ko})",
        )
    else:
        st.caption("(도구 결과 없음)")

    st.markdown("#### 위험 플래그")
    flags = (review_draft or {}).get("risk_flags") if isinstance(review_draft, dict) else None
    if not flags:
        flags = data.get("risk_flags") or []
    if flags:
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
    else:
        st.caption("(없음)")

    st.markdown("#### 인용 근거")
    cites = (review_draft or {}).get("citations") if isinstance(review_draft, dict) else None
    if not cites:
        cites = data.get("citations") or []
    if cites:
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
    else:
        st.caption("(없음)")

    st.markdown("#### 수정 제안")
    fixes = (review_draft or {}).get("suggested_fixes") if isinstance(review_draft, dict) else None
    if not fixes:
        fixes = data.get("suggested_fixes") or []
    if fixes:
        for i, fx in enumerate(fixes, 1):
            if not isinstance(fx, dict):
                continue
            with st.expander(f"제안 {i}: {fx.get('before', '')[:40]}..."):
                st.markdown(f"**변경 전:** {fx.get('before', '')}")
                st.markdown(f"**변경 후:** {fx.get('after', '')}")
                st.caption(f"이유: {fx.get('why', '')}")
    else:
        st.caption("(없음)")

    missing = data.get("missing_disclosures")
    if missing is None and isinstance(review_draft, dict):
        missing = review_draft.get("missing_disclosures")
    if missing is None:
        missing = []
    st.markdown("#### 누락된 필수 고지 (missing_disclosures)")
    if missing:
        for m in missing:
            if str(m).strip():
                st.write(f"- {m}")
    else:
        st.caption("(없음)")

    rec = None
    if isinstance(review_draft, dict):
        rec = review_draft.get("recommended_action")
    if not rec:
        rec = data.get("recommended_action")
    if rec:
        st.caption(f"에이전트 추천 결정: **{rec}**")


def render_decision_form(data: dict[str, Any], review_draft: dict[str, Any] | None) -> None:
    """approve / edit / reject 입력 폼. 제출 시 session_state['pending_resume'] 설정."""
    merged = {**(review_draft or {}), **data}
    creative = data.get("creative") if isinstance(data.get("creative"), dict) else {}
    default_json = json.dumps(creative, ensure_ascii=False, indent=2) if creative else "{}"

    st.markdown("---")
    st.subheader("최종 결정")
    st.caption("에이전트 초안은 참고용이며, 아래에서 승인·수정·반려를 확정합니다.")

    decision = st.radio(
        "결정",
        options=["approve", "edit", "reject"],
        format_func=lambda x: {"approve": "승인", "edit": "수정 반영", "reject": "반려"}[x],
        horizontal=True,
        key="human_decision_choice",
    )

    reason_default = ""
    if decision == "reject":
        reason_default = _build_reject_reason_template(merged)
    elif decision == "edit":
        reason_default = _build_edit_reason_template(merged)

    reason = st.text_area(
        "결정 사유 (감사 기록용 — 에이전트 초안 기반 템플릿이 자동 채워집니다)",
        value=reason_default,
        height=120,
        key="human_decision_reason",
        placeholder="내부 검토 메모 등",
    )

    final_text_json = default_json
    if decision == "edit":
        fixes = merged.get("suggested_fixes") or []
        if fixes:
            st.markdown("**에이전트 수정 제안 (참고)**")
            for i, fx in enumerate(fixes, 1):
                if not isinstance(fx, dict):
                    continue
                st.markdown(
                    f"**{i}.** 수정 전: `{fx.get('before', '')}`  \n"
                    f"수정 후: `{fx.get('after', '')}`  \n"
                    f"근거: {fx.get('why', '')}",
                )
        st.markdown("**수정된 소재(JSON)** — `creative`와 동일한 구조를 권장합니다.")
        final_text_json = st.text_area(
            "final_text",
            value=default_json,
            height=220,
            key="human_decision_final_json",
        )

    rejection_detail: dict[str, Any] = {}
    if decision == "reject":
        st.markdown("**반려 구조화 필드** (감사·재현용 — 에이전트 초안 기반 자동 채움)")

        top_flag = _top_risk_flag(merged)
        default_vt_label = str(top_flag.get("type", "")) if top_flag else ""
        vt_index = 0
        for idx, preset in enumerate(VIOLATION_PRESETS):
            if preset == default_vt_label:
                vt_index = idx
                break
        else:
            if default_vt_label:
                vt_index = VIOLATION_PRESETS.index("기타")

        vt = st.selectbox(
            "violation_type — 위반 유형",
            options=VIOLATION_PRESETS,
            index=vt_index,
            key="reject_violation_type",
        )
        custom_default = default_vt_label if vt_index == VIOLATION_PRESETS.index("기타") else ""
        custom_vt = st.text_input(
            "violation_type 직접 입력 (위에서 「기타」 선택 시 필수)",
            value=custom_default,
            key="reject_violation_custom",
            placeholder="예: 조건 고지 누락",
        )

        suggested = _suggested_policy_refs(merged)
        if suggested:
            st.caption(f"인용 근거에서 제안하는 policy_refs: `{suggested}`")
        policy_refs = st.text_input(
            "policy_refs — 근거 정책 문서 id 또는 파일명 (쉼표 구분)",
            value=suggested,
            key="reject_policy_refs",
            placeholder="ADP-001, ADP-002",
        )

        top_cite = _top_citation(merged)
        ev_default = str(top_cite.get("snippet") or "")[:500] if top_cite else ""
        ev = st.text_area(
            "evidence_snippet — 근거로 사용한 문서 스니펫",
            value=ev_default,
            key="reject_evidence",
            height=100,
        )

        first_suggested_fix = _first_fix(merged)
        fix_default = ""
        if first_suggested_fix:
            parts = []
            if first_suggested_fix.get("after"):
                parts.append(first_suggested_fix["after"])
            if first_suggested_fix.get("why"):
                parts.append(f"({first_suggested_fix['why']})")
            fix_default = " ".join(parts)
        fix = st.text_area(
            "suggested_fix — 수정 방향 (문구 교체·완화·고지 추가 등)",
            value=fix_default,
            key="reject_suggested_fix",
            height=80,
        )

        if vt == "기타":
            effective_vt = custom_vt.strip()
        else:
            effective_vt = vt
        refs_list = [s.strip() for s in policy_refs.split(",") if s.strip()]
        rejection_detail = {
            "violation_type": effective_vt,
            "policy_refs": refs_list,
            "evidence_snippet": ev.strip() or None,
            "suggested_fix": fix.strip() or None,
        }

    if st.button("결정 제출", type="primary", key="submit_human_decision"):
        payload: dict[str, Any] = {"decision": decision, "reason": reason.strip() or None}
        if decision == "edit":
            try:
                parsed = json.loads(final_text_json)
                final = parsed if isinstance(parsed, dict) else {"text": parsed}
            except json.JSONDecodeError:
                st.error("수정 소재 JSON 형식이 올바르지 않습니다.")
                return
            edit_fixes = merged.get("suggested_fixes") or []
            payload["final_text"] = {
                "before": {
                    "body_text": merged.get("body_text", ""),
                    "disclaimer_text": merged.get("disclaimer_text", ""),
                },
                "after": final,
                "suggested_fixes_ref": edit_fixes,
            }
        if decision == "reject":
            rd = rejection_detail
            if vt == "기타" and not custom_vt.strip():
                st.error("「기타」 선택 시 위반 유형을 직접 입력해 주세요.")
                return
            if not rd.get("violation_type"):
                st.error("반려 시 violation_type이 필요합니다.")
                return
            payload["rejection_detail"] = rd
        st.session_state["pending_resume"] = payload
