import pytest
from langchain_core.documents import Document as LangChainDocument

from app.config import Settings
from app.services.embedding_service import ConfigurationError, EmbeddingService
from app.services.rag_service import RagService
from app.services.vector_service import VectorService
from tests.conftest import DeterministicFakeEmbeddings, FakeGeminiChatModel


def test_vector_store_and_rag_grounding(tmp_path):
    settings = Settings(
        GOOGLE_API_KEY="test-key",
        CHROMA_PERSIST_DIRECTORY=str(tmp_path / "chroma"),
        UPLOAD_DIRECTORY=str(tmp_path / "uploads"),
        SQLITE_DB_PATH=str(tmp_path / "rag.db"),
    )
    emb_svc = EmbeddingService(settings)
    fake_emb = DeterministicFakeEmbeddings()
    emb_svc.get_embeddings = lambda: fake_emb  # type: ignore[method-assign]

    vector_svc = VectorService(settings, emb_svc)
    rag_svc = RagService(settings, vector_svc, llm_override=FakeGeminiChatModel())

    chunks = [
        LangChainDocument(
            page_content="Solar panels convert sunlight directly into electrical energy using photovoltaic cells.",
            metadata={
                "chunk_id": "doc1_chunk_0",
                "document_id": "doc1",
                "filename": "Energy_Guide.pdf",
                "page": 3,
                "chunk_index": 0,
            },
        ),
        LangChainDocument(
            page_content="Quarterly budget allocation prioritizes cloud infrastructure and security audits.",
            metadata={
                "chunk_id": "doc2_chunk_0",
                "document_id": "doc2",
                "filename": "Finance_Plan.pdf",
                "page": 1,
                "chunk_index": 0,
            },
        ),
    ]
    added = vector_svc.add_chunks(chunks)
    assert added == 2
    assert vector_svc.total_vectors() == 2

    # Metadata filter isolates retrieval to doc1
    filtered = vector_svc.similarity_search(
        query="budget allocation", top_k=3, document_ids=["doc1"]
    )
    assert len(filtered) == 1
    assert filtered[0].document_id == "doc1"
    assert filtered[0].page == 3

    # Full RAG invocation returns answer and source citations
    answer, sources = rag_svc.answer_question(
        question="How do solar panels work?",
        chat_history=[],
        has_ready_documents=True,
    )
    assert "Based on the uploaded documents" in answer
    assert len(sources) >= 1
    assert any(s.filename == "Energy_Guide.pdf" and s.page == 3 for s in sources)

    # Deleting document vectors removes them from ChromaDB
    vector_svc.delete_document_vectors("doc1")
    assert vector_svc.total_vectors() == 1


def test_rag_empty_knowledge_base_and_missing_api_key(tmp_path):
    settings = Settings(
        GOOGLE_API_KEY="",
        CHROMA_PERSIST_DIRECTORY=str(tmp_path / "chroma2"),
        UPLOAD_DIRECTORY=str(tmp_path / "uploads2"),
        SQLITE_DB_PATH=str(tmp_path / "rag2.db"),
    )
    emb_svc = EmbeddingService(settings)
    with pytest.raises(ConfigurationError, match="GOOGLE_API_KEY"):
        emb_svc.get_embeddings()

    vector_svc = VectorService(settings, emb_svc)
    rag_svc = RagService(settings, vector_svc)

    answer, sources = rag_svc.answer_question(
        question="Summarize this document.",
        has_ready_documents=False,
    )
    assert "No processed documents" in answer
    assert sources == []

    with pytest.raises(ConfigurationError, match="GOOGLE_API_KEY"):
        rag_svc.answer_question(
            question="What is in the document?",
            has_ready_documents=True,
        )
