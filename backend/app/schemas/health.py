from typing import Optional

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str
    app_name: str
    version: str
    gemini_configured: bool
    gemini_model: str
    embedding_model: str
    chroma_connected: bool
    document_count: int
    vector_count: int


class RuntimeSettingsResponse(BaseModel):
    gemini_configured: bool
    gemini_model: str
    gemini_embedding_model: str
    chunk_size: int
    chunk_overlap: int
    retrieval_top_k: int
    max_file_size_mb: int
    temperature: float


class RuntimeSettingsUpdate(BaseModel):
    gemini_model: Optional[str] = Field(default=None, min_length=2, max_length=100)
    chunk_size: Optional[int] = Field(default=None, ge=200, le=4000)
    chunk_overlap: Optional[int] = Field(default=None, ge=0, le=1000)
    retrieval_top_k: Optional[int] = Field(default=None, ge=1, le=15)
    temperature: Optional[float] = Field(default=None, ge=0.0, le=1.0)
