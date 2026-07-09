from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import transactional
from app.core.embeddings import get_embeddings
from app.db.models.policy import PolicyChunk, PolicyDocument
from app.db.models.review import RejectionCase


def _similarity_score(cosine_distance: float) -> float:
    """Map pgvector cosine distance to a [0, 1] similarity score (higher is better)."""
    # For L2-normalized embeddings, cosine distance is in [0, 2].
    return max(0.0, min(1.0, 1.0 - cosine_distance))


@dataclass(frozen=True)
class PolicyChunkHit:
    doc_id: str
    chunk_id: int
    snippet: str
    score: float
    title: str
    metadata: dict | None


@dataclass(frozen=True)
class RejectionCaseHit:
    case_id: int
    violation_type: str
    evidence_snippet: str | None
    suggested_fix: str | None
    policy_refs: list | None
    score: float


@transactional
async def search_policy_chunks(
    query: str,
    *,
    session: AsyncSession,
    top_k: int = 5,
) -> list[PolicyChunkHit]:
    """Vector search over ``policy_chunks`` (cosine distance)."""
    if top_k <= 0:
        return []

    embeddings = get_embeddings()
    query_vec = await embeddings.aembed_query(query)
    distance_expr = PolicyChunk.embedding.cosine_distance(query_vec)

    stmt = (
        select(
            PolicyChunk,
            PolicyDocument.policy_id,
            PolicyDocument.title,
            distance_expr.label("distance"),
        )
        .join(PolicyDocument, PolicyChunk.document_id == PolicyDocument.id)
        .order_by(distance_expr)
        .limit(top_k)
    )

    rows = (await session.execute(stmt)).all()
    hits: list[PolicyChunkHit] = []
    for chunk, policy_id, title, dist in rows:
        score = _similarity_score(float(dist))
        hits.append(
            PolicyChunkHit(
                doc_id=policy_id,
                chunk_id=chunk.id,
                snippet=chunk.chunk_text,
                score=score,
                title=title,
                metadata=chunk.extra_metadata,
            ),
        )
    return hits


@transactional
async def search_rejection_cases(
    query: str,
    *,
    session: AsyncSession,
    top_k: int = 3,
) -> list[RejectionCaseHit]:
    """Vector search over past ``rejection_cases`` embeddings."""
    if top_k <= 0:
        return []

    embeddings = get_embeddings()
    query_vec = await embeddings.aembed_query(query)
    distance_expr = RejectionCase.embedding.cosine_distance(query_vec)

    stmt = (
        select(RejectionCase, distance_expr.label("distance"))
        .order_by(distance_expr)
        .limit(top_k)
    )
    rows = (await session.execute(stmt)).all()

    hits: list[RejectionCaseHit] = []
    for case, dist in rows:
        score = _similarity_score(float(dist))
        hits.append(
            RejectionCaseHit(
                case_id=case.id,
                violation_type=case.violation_type,
                evidence_snippet=case.evidence_snippet,
                suggested_fix=case.suggested_fix,
                policy_refs=case.policy_refs,
                score=score,
            ),
        )
    return hits


@transactional
async def search_policy_and_rejection_cases(
    query: str,
    *,
    session: AsyncSession,
    policy_top_k: int = 5,
    case_top_k: int = 3,
) -> tuple[list[PolicyChunkHit], list[RejectionCaseHit]]:
    """Run policy and rejection-case retrieval in parallel logical units (sequential I/O here)."""
    policies = await search_policy_chunks(query, session=session, top_k=policy_top_k)
    cases = await search_rejection_cases(query, session=session, top_k=case_top_k)
    return policies, cases


def policy_hits_to_citation_dicts(hits: list[PolicyChunkHit]) -> list[dict]:
    """Shape policy hits into ``ReviewState.citations``-friendly dicts."""
    return [
        {
            "doc_id": h.doc_id,
            "snippet": h.snippet[:2000],
            "score": h.score,
            "title": h.title,
            "chunk_id": h.chunk_id,
        }
        for h in hits
    ]


def rejection_hits_to_dicts(hits: list[RejectionCaseHit]) -> list[dict]:
    """Lightweight dict view for agent state / logging."""
    return [
        {
            "case_id": h.case_id,
            "violation_type": h.violation_type,
            "evidence_snippet": h.evidence_snippet,
            "suggested_fix": h.suggested_fix,
            "policy_refs": h.policy_refs,
            "score": h.score,
        }
        for h in hits
    ]


@transactional
async def fetch_policy_chunks_for_query(
    query: str,
    *,
    session: AsyncSession,
    top_k: int = 8,
) -> list[PolicyChunkHit]:
    """Vector search over policy chunks with an application-managed session."""
    return await search_policy_chunks(query, session=session, top_k=top_k)


@transactional
async def fetch_policy_and_rejection_hits(
    query: str,
    *,
    session: AsyncSession,
    policy_top_k: int = 5,
    case_top_k: int = 3,
) -> tuple[list[PolicyChunkHit], list[RejectionCaseHit]]:
    """Retrieve policy chunks and similar rejection cases with an application-managed session."""
    return await search_policy_and_rejection_cases(
        query,
        session=session,
        policy_top_k=policy_top_k,
        case_top_k=case_top_k,
    )
