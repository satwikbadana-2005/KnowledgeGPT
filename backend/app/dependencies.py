from dataclasses import dataclass
from typing import Dict

from fastapi import Request

from app.config import Settings, get_settings
from app.database import Database
from app.services.document_service import DocumentService
from app.services.embedding_service import EmbeddingService
from app.services.rag_service import RagService
from app.services.vector_service import VectorService


@dataclass
class AppContainer:
    settings: Settings
    db: Database
    document_service: DocumentService
    embedding_service: EmbeddingService
    vector_service: VectorService
    rag_service: RagService

    def apply_runtime_overrides(self, overrides: Dict[str, str]) -> None:
        if "gemini_model" in overrides and overrides["gemini_model"]:
            self.settings.gemini_model = overrides["gemini_model"]
        if "chunk_size" in overrides:
            self.settings.chunk_size = int(overrides["chunk_size"])
        if "chunk_overlap" in overrides:
            self.settings.chunk_overlap = int(overrides["chunk_overlap"])
        if "retrieval_top_k" in overrides:
            self.settings.retrieval_top_k = int(overrides["retrieval_top_k"])
        if "temperature" in overrides:
            self.settings.temperature = float(overrides["temperature"])


def create_container(settings: Settings | None = None) -> AppContainer:
    cfg = settings or get_settings()
    cfg.ensure_directories()
    db = Database(cfg.db_path)
    document_service = DocumentService()
    embedding_service = EmbeddingService(cfg)
    vector_service = VectorService(cfg, embedding_service)
    rag_service = RagService(cfg, vector_service)
    container = AppContainer(
        settings=cfg,
        db=db,
        document_service=document_service,
        embedding_service=embedding_service,
        vector_service=vector_service,
        rag_service=rag_service,
    )
    container.apply_runtime_overrides(db.get_all_runtime_overrides())
    return container


def get_container(request: Request) -> AppContainer:
    return request.app.state.container
