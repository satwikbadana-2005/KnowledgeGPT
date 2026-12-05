from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env."""

    model_config = SettingsConfigDict(
        env_file=str(BACKEND_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "KnowledgeGPT"
    app_version: str = "1.0.0"

    # Gemini API configuration
    google_api_key: str = Field(default="", alias="GOOGLE_API_KEY")
    gemini_model: str = Field(default="gemini-4-hydrogen", alias="GEMINI_MODEL")
    gemini_embedding_model: str = Field(
        default="gemini-embedding-001", alias="GEMINI_EMBEDDING_MODEL"
    )

    # Storage paths
    chroma_persist_directory: str = Field(
        default="./chroma_db", alias="CHROMA_PERSIST_DIRECTORY"
    )
    upload_directory: str = Field(default="./uploads", alias="UPLOAD_DIRECTORY")
    sqlite_db_path: str = Field(default="./knowledgegpt.db", alias="SQLITE_DB_PATH")

    # RAG pipeline configuration
    chunk_size: int = Field(default=1000, ge=200, le=4000, alias="CHUNK_SIZE")
    chunk_overlap: int = Field(default=200, ge=0, le=1000, alias="CHUNK_OVERLAP")
    retrieval_top_k: int = Field(default=5, ge=1, le=15, alias="RETRIEVAL_TOP_K")
    max_file_size_mb: int = Field(default=25, ge=1, le=100, alias="MAX_FILE_SIZE_MB")
    temperature: float = Field(default=0.2, ge=0.0, le=1.0, alias="LLM_TEMPERATURE")

    # CORS
    cors_origins: str = Field(
        default="http://localhost:5173,http://127.0.0.1:5173",
        alias="CORS_ORIGINS",
    )
    cors_origin_regex: str = Field(default="", alias="CORS_ORIGIN_REGEX")

    def resolve_path(self, raw_path: str) -> Path:
        path = Path(raw_path)
        if not path.is_absolute():
            path = (BACKEND_ROOT / path).resolve()
        return path

    @property
    def chroma_path(self) -> Path:
        return self.resolve_path(self.chroma_persist_directory)

    @property
    def upload_path(self) -> Path:
        return self.resolve_path(self.upload_directory)

    @property
    def db_path(self) -> Path:
        return self.resolve_path(self.sqlite_db_path)

    @property
    def cors_origin_list(self) -> List[str]:
        return [
            origin.strip().rstrip("/")
            for origin in self.cors_origins.split(",")
            if origin.strip()
        ]

    @property
    def max_file_size_bytes(self) -> int:
        return self.max_file_size_mb * 1024 * 1024

    def is_gemini_configured(self) -> bool:
        key = (self.google_api_key or "").strip()
        return bool(key) and key != "your_gemini_api_key"

    def ensure_directories(self) -> None:
        self.chroma_path.mkdir(parents=True, exist_ok=True)
        self.upload_path.mkdir(parents=True, exist_ok=True)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.ensure_directories()
    return settings
