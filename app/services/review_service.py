from __future__ import annotations

from typing import Any, Literal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import AsyncSessionLocal
from app.core.embeddings import get_embeddings
from app.db.models.creative import Creative
from app.db.models.review import RejectionCase, Review, ReviewDecision
from app.schemas.metrics import MetricsSummary
from app.services.metrics.summary import get_metrics_summary


async def _apply_edit_to_creative_row(
    session: AsyncSession,
    creative_id: str,
    final_text: Any,
) -> None:
    """``edit`` 결정 시 ``final_text.after``를 creatives 본문/고지 컬럼에 반영한다."""
    if not (creative_id and isinstance(final_text, dict)):
        return
    after = final_text.get("after")
    if not isinstance(after, dict):
        return
    row = await session.scalar(
        select(Creative).where(Creative.creative_id == creative_id),
    )
    if row is None:
        return
    if "body_text" in after:
        row.body_text = str(after["body_text"])
    if "disclaimer_text" in after:
        row.disclaimer_text = str(after["disclaimer_text"])


def embedding_text_from_rejection_detail(
    rejection_detail: dict[str, Any],
    citations: list[dict] | None = None,
) -> str:
    """반려 케이스 임베딩 텍스트를 생성한다.

    citations가 제공되면 policy_refs와 매핑하여 실제 정책 내용을 포함시킨다.
    이를 통해 반려 케이스 임베딩이 정책의 의미론적 맥락을 포함해
    "유사 위반 검색" 정확도가 향상된다.
    """
    vt = str(rejection_detail.get("violation_type", ""))
    ev = str(rejection_detail.get("evidence_snippet") or "")
    fix = str(rejection_detail.get("suggested_fix") or "")
    refs = rejection_detail.get("policy_refs") or []
    ref_s = " ".join(str(x) for x in refs) if isinstance(refs, list) else str(refs)

    base = f"[위반 유형] {vt}\n[위반 근거] {ev}\n[수정 제안] {fix}\n[정책 참조] {ref_s}"

    if citations:
        ref_set = {str(r) for r in (refs if isinstance(refs, list) else [refs])}
        matched = [c for c in citations if c.get("doc_id") in ref_set]
        if matched:
            policy_lines = "\n".join(
                f"{c.get('doc_id', '')} ({c.get('title', '')}): {str(c.get('snippet', ''))[:500]}"
                for c in matched
            )
            base += f"\n\n[관련 정책 내용]\n{policy_lines}"

    return base.strip()


def normalize_rejection_detail(raw: Any) -> dict[str, Any] | None:
    """
    과제 명세: violation_type, policy_refs, evidence_snippet, suggested_fix 구조화 저장.
    violation_type이 비어 있으면 None (저장 불가).
    """
    if not isinstance(raw, dict):
        return None
    vt = str(raw.get("violation_type", "")).strip()
    if not vt:
        return None
    refs_raw = raw.get("policy_refs")
    if refs_raw is None:
        refs: list[str] = []
    elif isinstance(refs_raw, str):
        refs = [s.strip() for s in refs_raw.split(",") if s.strip()]
    elif isinstance(refs_raw, list):
        refs = [str(x).strip() for x in refs_raw if str(x).strip()]
    else:
        refs = [str(refs_raw).strip()] if str(refs_raw).strip() else []
    ev = raw.get("evidence_snippet")
    ev_s = str(ev).strip() if ev is not None else ""
    fix = raw.get("suggested_fix")
    fix_s = str(fix).strip() if fix is not None else ""
    return {
        "violation_type": vt,
        "policy_refs": refs,
        "evidence_snippet": ev_s or None,
        "suggested_fix": fix_s or None,
    }


async def persist_human_review_result(
    *,
    creative_id: str,
    creative: dict[str, Any] | Any,
    human_decision: Literal["approve", "edit", "reject"],
    human_reason: str | None = None,
    final_text: Any = None,
    decided_by: str | None = None,
    rejection_detail_norm: dict[str, Any] | None = None,
    risk_flags: Any = None,
    citations: Any = None,
    suggested_fixes: Any = None,
    risk_score: Any = None,
    missing_disclosures: Any = None,
    evidence_sufficiency: Any = None,
    draft_summary: Any = None,
    latency_ms: Any = None,
) -> tuple[int, MetricsSummary]:
    """
    Persist a completed human review (review row, decision, optional rejection case)
    and return ``(review_id, metrics_after_commit)``.
    For ``reject``, pass ``rejection_detail_norm`` from :func:`normalize_rejection_detail`.
    """
    async with AsyncSessionLocal() as session:
        review = Review(
            creative_id=creative_id or "",
            creative_data=creative if isinstance(creative, dict) else {"raw": creative},
            risk_flags=risk_flags,
            citations=citations,
            suggested_fixes=suggested_fixes,
            risk_score=risk_score,
            missing_disclosures=missing_disclosures,
            evidence_sufficiency=evidence_sufficiency,
            draft_summary=draft_summary,
            latency_ms=latency_ms,
        )
        session.add(review)
        await session.flush()

        decision = ReviewDecision(
            review_id=review.id,
            decision_type=human_decision,
            reason=human_reason,
            final_text=final_text,
            decided_by=decided_by,
        )
        session.add(decision)
        await session.flush()

        if human_decision == "edit":
            await _apply_edit_to_creative_row(session, creative_id, final_text)

        if human_decision == "reject":
            assert rejection_detail_norm is not None
            detail = rejection_detail_norm
            emb_text = embedding_text_from_rejection_detail(detail, citations=citations)
            vector = await get_embeddings().aembed_query(emb_text or "rejection")
            rc = RejectionCase(
                decision_id=decision.id,
                violation_type=detail["violation_type"],
                policy_refs=detail["policy_refs"],
                evidence_snippet=detail.get("evidence_snippet"),
                suggested_fix=detail.get("suggested_fix"),
                embedding_text=emb_text,
                embedding=vector,
            )
            session.add(rc)

        await session.commit()

        metrics = await get_metrics_summary(session)

    return review.id, metrics
