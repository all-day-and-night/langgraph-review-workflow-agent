from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import AsyncSessionLocal
from app.core.embeddings import get_embeddings
from app.db.models.policy import PolicyChunk, PolicyDocument


async def ingest_policy_document(
    session: AsyncSession,
    policy_id: str,
    title: str,
    content: str,
    category: str | None = None,
) -> PolicyDocument:
    """
    Embed the full ``content`` as a single chunk and persist ``policy_documents`` +
    ``policy_chunks`` rows. Replaces an existing document with the same ``policy_id``.
    """
    text = content.strip()
    if not text:
        raise ValueError("Policy content is empty.")
    chunks = [text]

    embeddings = get_embeddings()
    vectors = await embeddings.aembed_documents(chunks)

    existing = await session.scalar(
        select(PolicyDocument).where(PolicyDocument.policy_id == policy_id),
    )
    if existing:
        await session.delete(existing)
        await session.flush()

    document = PolicyDocument(
        policy_id=policy_id,
        title=title,
        category=category,
        content=content,
    )
    session.add(document)
    await session.flush()

    for idx, (chunk_text, vector) in enumerate(zip(chunks, vectors, strict=True)):
        session.add(
            PolicyChunk(
                document_id=document.id,
                chunk_text=chunk_text,
                embedding=vector,
                extra_metadata={"section_index": idx, "policy_id": policy_id},
            ),
        )

    await session.flush()
    return document


async def ingest_policy_file(
    session: AsyncSession,
    path: str | Path,
    policy_id: str | None = None,
    title: str | None = None,
    category: str | None = None,
) -> PolicyDocument:
    """Load a Markdown file from disk and ingest it via :func:`ingest_policy_document`."""
    file_path = Path(path)
    content = file_path.read_text(encoding="utf-8")
    resolved_id = policy_id or file_path.stem
    resolved_title = title or file_path.stem
    return await ingest_policy_document(
        session,
        policy_id=resolved_id,
        title=resolved_title,
        content=content,
        category=category,
    )


async def delete_policy_by_id(session: AsyncSession, policy_id: str) -> bool:
    """Remove a policy document and its chunks. Returns whether a row was deleted."""
    doc = await session.scalar(
        select(PolicyDocument).where(PolicyDocument.policy_id == policy_id),
    )
    if doc is None:
        return False
    await session.delete(doc)
    return True


@dataclass(frozen=True)
class PolicyCatalogEntry:
    policy_id: str
    title: str
    category: str | None
    chunk_count: int
    created_at: datetime


async def list_policy_catalog() -> list[PolicyCatalogEntry]:
    """List ingested policy documents with chunk counts (newest first)."""
    async with AsyncSessionLocal() as session:
        stmt = (
            select(
                PolicyDocument.policy_id,
                PolicyDocument.title,
                PolicyDocument.category,
                PolicyDocument.created_at,
                func.count(PolicyChunk.id).label("chunk_count"),
            )
            .outerjoin(PolicyChunk, PolicyChunk.document_id == PolicyDocument.id)
            .group_by(PolicyDocument.id)
            .order_by(PolicyDocument.created_at.desc())
        )
        rows = (await session.execute(stmt)).all()

    return [
        PolicyCatalogEntry(
            policy_id=r.policy_id,
            title=r.title,
            category=r.category,
            chunk_count=int(r.chunk_count or 0),
            created_at=r.created_at,
        )
        for r in rows
    ]


@dataclass(frozen=True)
class PolicyIngestOutcome:
    policy_id: str
    title: str
    chunk_count: int


async def ingest_policy_and_commit(
    *,
    policy_id: str,
    title: str,
    content: str,
    category: str | None = None,
) -> PolicyIngestOutcome:
    """Ingest a policy document in a new session, commit, and return chunk count."""
    async with AsyncSessionLocal() as session:
        doc = await ingest_policy_document(
            session,
            policy_id=policy_id,
            title=title,
            content=content,
            category=category,
        )
        cnt = await session.scalar(
            select(func.count()).select_from(PolicyChunk).where(
                PolicyChunk.document_id == doc.id,
            ),
        )
        await session.commit()

    return PolicyIngestOutcome(
        policy_id=doc.policy_id,
        title=doc.title,
        chunk_count=int(cnt or 0),
    )
