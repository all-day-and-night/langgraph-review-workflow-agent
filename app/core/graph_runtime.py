from __future__ import annotations

from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.graph.state import CompiledStateGraph
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool

from app.core.config import Settings, get_settings

_pool: AsyncConnectionPool | None = None
_checkpointer: AsyncPostgresSaver | None = None


def _sqlalchemy_dsn_to_psycopg_conninfo(dsn: str) -> str:
    """Strip the SQLAlchemy async driver prefix so psycopg can use the URI."""
    if "+psycopg" in dsn:
        return dsn.replace("postgresql+psycopg", "postgresql", 1)
    return dsn


async def start_graph_runtime(settings: Settings | None = None) -> None:
    """Open the checkpoint pool, run checkpointer setup, and register the compliance agent."""
    global _pool, _checkpointer

    from app.agents.registry import AgentRegistry

    if AgentRegistry.has("compliance"):
        return

    cfg = settings or get_settings()
    conninfo = _sqlalchemy_dsn_to_psycopg_conninfo(str(cfg.database_url))

    pool = AsyncConnectionPool(
        conninfo=conninfo,
        kwargs={"autocommit": True, "prepare_threshold": 0, "row_factory": dict_row},
        min_size=1,
        max_size=10,
        open=False,
    )
    await pool.open()

    checkpointer = AsyncPostgresSaver(pool)
    await checkpointer.setup()

    from app.agents.graph import build_compliance_agent

    AgentRegistry.register("compliance", build_compliance_agent(checkpointer))

    _pool = pool
    _checkpointer = checkpointer


async def stop_graph_runtime() -> None:
    """Close the connection pool and deregister all agents."""
    global _pool, _checkpointer

    from app.agents.registry import AgentRegistry

    AgentRegistry.clear()

    if _pool is not None:
        await _pool.close()
    _pool = None
    _checkpointer = None


def get_review_graph() -> CompiledStateGraph:
    from app.agents.registry import AgentRegistry

    return AgentRegistry.get("compliance")
