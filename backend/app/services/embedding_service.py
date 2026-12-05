from langchain_core.embeddings import Embeddings
from langchain_google_genai import GoogleGenerativeAIEmbeddings

from app.config import Settings


class ConfigurationError(Exception):
    """Raised when required Gemini API credentials or config are missing."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class ExternalServiceError(Exception):
    """Raised when Gemini API or ChromaDB encounters an operational error."""

    def __init__(self, message: str, status_code: int = 502) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class EmbeddingService:
    """Provides Google Gemini embedding models for document and query vectorization."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def get_embeddings(self) -> Embeddings:
        if not self.settings.is_gemini_configured():
            raise ConfigurationError(
                "GOOGLE_API_KEY is not configured. Please add a valid Gemini API key in backend/.env and restart the backend."
            )

        try:
            return GoogleGenerativeAIEmbeddings(
                model=self.settings.gemini_embedding_model,
                google_api_key=self.settings.google_api_key,
            )
        except Exception as exc:
            raise ExternalServiceError(
                f"Failed to initialize Gemini embedding model '{self.settings.gemini_embedding_model}': {exc}"
            ) from exc
