from pathlib import Path

from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from tests.test_document_service import build_minimal_pdf


def test_end_to_end_document_and_chat_lifecycle(test_app_and_container):
    app, container = test_app_and_container
    client = TestClient(app)

    # 1. Health check
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    assert health.json()["gemini_configured"] is True

    # 2. Upload valid PDF
    pdf_bytes = build_minimal_pdf(
        [
            "KnowledgeGPT retrieves document passages using semantic vector search.",
            "ChromaDB stores persistent embeddings for uploaded PDF, DOCX, and TXT files.",
        ]
    )
    upload_res = client.post(
        "/api/documents/upload",
        files={"file": ("Architecture.pdf", pdf_bytes, "application/pdf")},
    )
    assert upload_res.status_code == 201
    doc_data = upload_res.json()["document"]
    doc_id = doc_data["id"]
    assert doc_data["filename"] == "Architecture.pdf"
    assert doc_data["status"] == "ready"
    assert doc_data["page_count"] == 2
    assert doc_data["chunk_count"] >= 2

    # 3. Duplicate filename is safely disambiguated
    dup_res = client.post(
        "/api/documents/upload",
        files={"file": ("Architecture.pdf", pdf_bytes, "application/pdf")},
    )
    assert dup_res.status_code == 201
    dup_doc = dup_res.json()["document"]
    assert dup_doc["filename"] == "Architecture (2).pdf"
    assert dup_res.json()["renamed_from"] == "Architecture.pdf"

    # 4. List & preview documents
    list_res = client.get("/api/documents")
    assert list_res.status_code == 200
    assert list_res.json()["total"] == 2

    preview_res = client.get(f"/api/documents/{doc_id}/preview")
    assert preview_res.status_code == 200
    assert len(preview_res.json()["chunks"]) >= 2

    # 5. Unsupported format rejected cleanly
    bad_res = client.post(
        "/api/documents/upload",
        files={"file": ("image.png", b"PNGDATA", "image/png")},
    )
    assert bad_res.status_code == 400

    # 6. Chat creation, follow-up question, and source citations
    chat_res = client.post(
        "/api/chat",
        json={"question": "How does KnowledgeGPT retrieve passages?"},
    )
    assert chat_res.status_code == 200
    chat_body = chat_res.json()
    chat_id = chat_body["chat_id"]
    assert len(chat_body["sources"]) >= 1
    assert chat_body["assistant_message"]["role"] == "assistant"

    followup_res = client.post(
        "/api/chat",
        json={"chat_id": chat_id, "question": "What stores the embeddings?"},
    )
    assert followup_res.status_code == 200

    # 7. Chat history retrieval & deletion
    chats_list = client.get("/api/chats")
    assert chats_list.status_code == 200
    assert chats_list.json()["total"] == 1

    chat_detail = client.get(f"/api/chats/{chat_id}")
    assert chat_detail.status_code == 200
    assert len(chat_detail.json()["messages"]) == 4

    del_chat = client.delete(f"/api/chats/{chat_id}")
    assert del_chat.status_code == 200
    assert client.get(f"/api/chats/{chat_id}").status_code == 404

    # 8. Delete documents and confirm vectors + files are removed
    assert container.vector_service.total_vectors() >= 2
    del_doc1 = client.delete(f"/api/documents/{doc_id}")
    assert del_doc1.status_code == 200
    del_doc2 = client.delete(f"/api/documents/{dup_doc['id']}")
    assert del_doc2.status_code == 200
    assert container.vector_service.total_vectors() == 0
    assert client.get("/api/documents").json()["total"] == 0


def test_settings_validation_and_missing_api_key_error(tmp_path: Path):
    settings = Settings(
        GOOGLE_API_KEY="your_gemini_api_key",
        CHROMA_PERSIST_DIRECTORY=str(tmp_path / "chroma"),
        UPLOAD_DIRECTORY=str(tmp_path / "uploads"),
        SQLITE_DB_PATH=str(tmp_path / "db.sqlite"),
    )
    app = create_app(settings)
    client = TestClient(app)

    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["gemini_configured"] is False

    upload_res = client.post(
        "/api/documents/upload",
        files={"file": ("hello.txt", b"Hello world content", "text/plain")},
    )
    assert upload_res.status_code == 503
    assert "GOOGLE_API_KEY" in upload_res.json()["detail"]

    bad_settings = client.patch(
        "/api/settings", json={"chunk_size": 300, "chunk_overlap": 400}
    )
    assert bad_settings.status_code == 400
