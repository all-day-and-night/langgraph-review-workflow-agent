from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import app.core.trace.tracing  # noqa: F401 — Phoenix / OTel registration side effects
from app.agents.registry import AgentRegistry
from app.api.routes import chat as chat_routes
from app.api.routes import ingest as ingest_routes
from app.api.routes import metrics as metrics_routes
from app.api.routes import rejections as rejections_routes
from app.api.routes import reviews as reviews_routes
from app.core.config import get_settings
from app.core.exceptions import register_exception_handler
from app.core.graph_runtime import start_graph_runtime, stop_graph_runtime


@asynccontextmanager
async def lifespan(_app: FastAPI):
    await start_graph_runtime()
    AgentRegistry.print_agents()
    yield
    await stop_graph_runtime()


def _configure_logging(level_name: str) -> None:
    level = getattr(logging, level_name.upper(), logging.INFO)
    for name in ("app.agent", "app.api", "app.services"):
        logging.getLogger(name).setLevel(level)


def create_app() -> FastAPI:
    settings = get_settings()
    _configure_logging(settings.log_level)
    fastapi_app = FastAPI(title="Compliance Agent API", lifespan=lifespan)

    fastapi_app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["*"],
        expose_headers=["*"],
    )
    register_exception_handler(fastapi_app)

    fastapi_app.include_router(chat_routes.router, prefix="/api/v1", tags=["chat"])
    fastapi_app.include_router(ingest_routes.router, prefix="/api/v1", tags=["policies"])
    fastapi_app.include_router(metrics_routes.router, prefix="/api/v1", tags=["metrics"])
    fastapi_app.include_router(reviews_routes.router, prefix="/api/v1", tags=["reviews"])
    fastapi_app.include_router(rejections_routes.router, prefix="/api/v1", tags=["rejections"])

    @fastapi_app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok", "env": settings.app_env}

    return fastapi_app


app = create_app()
