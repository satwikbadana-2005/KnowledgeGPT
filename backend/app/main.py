from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import Settings, get_settings
from app.dependencies import create_container
from app.routes import chat, documents, health


def create_app(settings: Optional[Settings] = None) -> FastAPI:
    cfg = settings or get_settings()

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        application.state.container = create_container(cfg)
        yield

    application = FastAPI(
        title=cfg.app_name,
        version=cfg.app_version,
        description="AI-Powered Document Question Answering API using LangChain, ChromaDB, and Google Gemini.",
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_origin_list,
        allow_origin_regex=cfg.cors_origin_regex or None,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @application.get("/", tags=["Root"])
    async def root():
        return {
            "status": "ok",
            "service": cfg.app_name,
            "version": cfg.app_version,
            "docs": "/docs",
            "health": "/api/health",
        }

    application.include_router(health.router)
    application.include_router(documents.router)
    application.include_router(chat.router)

    # Ensure container is also available when TestClient is constructed without lifespan or in unit tests
    if not hasattr(application.state, "container"):
        application.state.container = create_container(cfg)

    return application


app = create_app()
