from fastapi import APIRouter, Depends, HTTPException, status

from app.dependencies import AppContainer, get_container
from app.schemas.health import (
    HealthResponse,
    RuntimeSettingsResponse,
    RuntimeSettingsUpdate,
)

router = APIRouter(prefix="/api", tags=["Health & Settings"])


@router.get("/health", response_model=HealthResponse)
async def health_check(
    container: AppContainer = Depends(get_container),
) -> HealthResponse:
    chroma_ok = container.vector_service.is_connected()
    doc_count = container.db.count_ready_documents()
    vec_count = container.vector_service.total_vectors() if chroma_ok else 0
    return HealthResponse(
        status="ok" if chroma_ok else "degraded",
        app_name=container.settings.app_name,
        version=container.settings.app_version,
        gemini_configured=container.settings.is_gemini_configured(),
        gemini_model=container.settings.gemini_model,
        embedding_model=container.settings.gemini_embedding_model,
        chroma_connected=chroma_ok,
        document_count=doc_count,
        vector_count=vec_count,
    )


@router.get("/settings", response_model=RuntimeSettingsResponse)
async def get_runtime_settings(
    container: AppContainer = Depends(get_container),
) -> RuntimeSettingsResponse:
    s = container.settings
    return RuntimeSettingsResponse(
        gemini_configured=s.is_gemini_configured(),
        gemini_model=s.gemini_model,
        gemini_embedding_model=s.gemini_embedding_model,
        chunk_size=s.chunk_size,
        chunk_overlap=s.chunk_overlap,
        retrieval_top_k=s.retrieval_top_k,
        max_file_size_mb=s.max_file_size_mb,
        temperature=s.temperature,
    )


@router.patch("/settings", response_model=RuntimeSettingsResponse)
async def update_runtime_settings(
    payload: RuntimeSettingsUpdate,
    container: AppContainer = Depends(get_container),
) -> RuntimeSettingsResponse:
    s = container.settings
    new_chunk_size = payload.chunk_size if payload.chunk_size is not None else s.chunk_size
    new_overlap = (
        payload.chunk_overlap if payload.chunk_overlap is not None else s.chunk_overlap
    )
    if new_overlap >= new_chunk_size:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="chunk_overlap must be smaller than chunk_size.",
        )

    updates = payload.model_dump(exclude_none=True)
    container.db.set_runtime_overrides(updates)
    container.apply_runtime_overrides({k: str(v) for k, v in updates.items()})

    return RuntimeSettingsResponse(
        gemini_configured=s.is_gemini_configured(),
        gemini_model=s.gemini_model,
        gemini_embedding_model=s.gemini_embedding_model,
        chunk_size=s.chunk_size,
        chunk_overlap=s.chunk_overlap,
        retrieval_top_k=s.retrieval_top_k,
        max_file_size_mb=s.max_file_size_mb,
        temperature=s.temperature,
    )
