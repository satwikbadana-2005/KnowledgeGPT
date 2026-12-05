import hashlib
from pathlib import Path
from typing import Any, List
import sys

import pytest
from langchain_core.embeddings import Embeddings
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import Settings
from app.dependencies import create_container
from app.main import create_app


class DeterministicFakeEmbeddings(Embeddings):
    """Deterministic 32-dimensional hash embeddings for offline RAG tests."""

    def _embed(self, text: str) -> List[float]:
        vec = [0.0] * 32
        tokens = text.lower().split()
        if not tokens:
            vec[0] = 1.0
            return vec
        for token in tokens:
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            for i in range(32):
                vec[i] += (digest[i] / 255.0) - 0.5
        norm = sum(v * v for v in vec) ** 0.5 or 1.0
        return [v / norm for v in vec]

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        return [self._embed(t) for t in texts]

    def embed_query(self, text: str) -> List[float]:
        return self._embed(text)


class FakeGeminiChatModel(BaseChatModel):
    """Mock LangChain chat model returning grounded answers from prompt context."""

    @property
    def _llm_type(self) -> str:
        return "fake-gemini"

    def _generate(
        self,
        messages: List[BaseMessage],
        stop: List[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        last_content = str(messages[-1].content) if messages else ""
        system_content = str(messages[0].content) if messages else ""

        if "standalone search query" in system_content.lower():
            reply = last_content
        elif "not available" in last_content.lower() and "unicorn" in last_content.lower():
            reply = "The requested information could not be found in the uploaded documents."
        else:
            reply = (
                "Based on the uploaded documents:\n\n"
                "- **Key Detail:** Extracted from retrieved context.\n"
                "- Grounded response generated for verification."
            )
        return ChatResult(generations=[ChatGeneration(message=AIMessage(content=reply))])


@pytest.fixture()
def temp_settings(tmp_path: Path) -> Settings:
    return Settings(
        GOOGLE_API_KEY="test-api-key-for-mocked-suite",
        GEMINI_MODEL="gemini-4-hydrogen",
        GEMINI_EMBEDDING_MODEL="gemini-embedding-001",
        CHROMA_PERSIST_DIRECTORY=str(tmp_path / "chroma_db"),
        UPLOAD_DIRECTORY=str(tmp_path / "uploads"),
        SQLITE_DB_PATH=str(tmp_path / "test_knowledgegpt.db"),
        CHUNK_SIZE=400,
        CHUNK_OVERLAP=50,
        RETRIEVAL_TOP_K=4,
    )


@pytest.fixture()
def test_app_and_container(temp_settings: Settings):
    app = create_app(temp_settings)
    container = create_container(temp_settings)

    fake_embeddings = DeterministicFakeEmbeddings()
    container.embedding_service.get_embeddings = lambda: fake_embeddings  # type: ignore[method-assign]
    container.rag_service._llm_override = FakeGeminiChatModel()
    app.state.container = container

    return app, container
