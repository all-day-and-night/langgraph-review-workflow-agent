from __future__ import annotations

from fastapi import APIRouter

from app.schemas.ingest import (
    PolicyIngestRequest,
    PolicyIngestResponse,
    PolicyListItem,
    PolicyListResponse,
)
from app.services.ingest_service import ingest_policy_and_commit, list_policy_catalog

router = APIRouter()


@router.post("/policies/ingest", response_model=PolicyIngestResponse)
async def ingest_policy(body: PolicyIngestRequest) -> PolicyIngestResponse:
    outcome = await ingest_policy_and_commit(
        policy_id=body.policy_id,
        title=body.title,
        content=body.content,
        category=body.category,
    )
    return PolicyIngestResponse(
        policy_id=outcome.policy_id,
        title=outcome.title,
        chunk_count=outcome.chunk_count,
    )


@router.get("/policies", response_model=PolicyListResponse)
async def list_policies() -> PolicyListResponse:
    catalog = await list_policy_catalog()
    items = [
        PolicyListItem(
            policy_id=e.policy_id,
            title=e.title,
            category=e.category,
            chunk_count=e.chunk_count,
            created_at=e.created_at,
        )
        for e in catalog
    ]
    return PolicyListResponse(items=items)
