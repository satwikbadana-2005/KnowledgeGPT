from pathlib import Path
import uuid

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status

from app.dependencies import AppContainer, get_container
from app.schemas.documents import (
    DeleteDocumentResponse,
    DocumentChunkPreview,
    DocumentListResponse,
    DocumentPreviewResponse,
    DocumentRecord,
    DocumentUploadResponse,
)
from app.services.document_service import DocumentValidationError
from app.services.embedding_service import ConfigurationError, ExternalServiceError
from app.utils.text_processing import (
    compute_sha256,
    disambiguate_filename,
    sanitize_filename,
)

router = APIRouter(prefix="/api/documents", tags=["Documents"])


@router.post(
    "/upload",
    response_model=DocumentUploadResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_document(
    file: UploadFile = File(...),
    container: AppContainer = Depends(get_container),
) -> DocumentUploadResponse:
    original_filename = file.filename or "untitled"
    safe_name = sanitize_filename(original_filename)
    content = await file.read()

    # 1. Validate format, size, and signature
    try:
        file_type = container.document_service.validate_upload(
            filename=safe_name,
            content=content,
            max_file_size_bytes=container.settings.max_file_size_bytes,
        )
    except DocumentValidationError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    # 2. Ensure Gemini embeddings are configured before indexing
    if not container.settings.is_gemini_configured():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="GOOGLE_API_KEY is not configured. Please add your Gemini API key to backend/.env and restart the server.",
        )

    # 3. Safely disambiguate duplicate display filenames
    existing_docs = container.db.list_documents()
    existing_names = [doc["filename"] for doc in existing_docs]
    display_filename = disambiguate_filename(safe_name, existing_names)
    renamed_from = safe_name if display_filename != safe_name else None

    doc_id = str(uuid.uuid4())
    stored_path = container.settings.upload_path / f"{doc_id}_{safe_name}"
    content_hash = compute_sha256(content)

    stored_path.write_bytes(content)
    container.db.create_document(
        document_id=doc_id,
        filename=display_filename,
        original_filename=original_filename,
        stored_path=str(stored_path),
        file_type=file_type,
        file_size=len(content),
        content_hash=content_hash,
        status="processing",
    )

    try:
        # 4. Extract text & preserve page metadata
        sections, page_count = container.document_service.extract_sections(
            stored_path, file_type
        )
        # 5. Split text into chunks
        lc_chunks, db_chunks = container.document_service.create_chunks(
            sections=sections,
            document_id=doc_id,
            filename=display_filename,
            chunk_size=container.settings.chunk_size,
            chunk_overlap=container.settings.chunk_overlap,
        )
        # 6. Generate embeddings and persist in ChromaDB
        container.vector_service.add_chunks(lc_chunks)
        # 7. Mark ready and save chunk text in SQLite only after ChromaDB succeeds
        record_dict = container.db.update_document_ready(
            document_id=doc_id,
            page_count=page_count,
            chunks=db_chunks,
        )
    except DocumentValidationError as exc:
        container.db.delete_document(doc_id)
        if stored_path.exists():
            stored_path.unlink(missing_ok=True)
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    except ConfigurationError as exc:
        container.db.delete_document(doc_id)
        if stored_path.exists():
            stored_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=exc.message
        ) from exc
    except ExternalServiceError as exc:
        container.db.delete_document(doc_id)
        if stored_path.exists():
            stored_path.unlink(missing_ok=True)
        try:
            container.vector_service.delete_document_vectors(doc_id)
        except Exception:
            pass
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    except Exception as exc:
        container.db.delete_document(doc_id)
        if stored_path.exists():
            stored_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Unexpected error while processing document: {exc}",
        ) from exc

    message = f"Processed '{display_filename}' ({len(db_chunks)} chunks indexed)."
    if renamed_from:
        message = (
            f"Duplicate filename detected; saved as '{display_filename}' "
            f"({len(db_chunks)} chunks indexed)."
        )

    return DocumentUploadResponse(
        document=DocumentRecord(**record_dict),
        message=message,
        renamed_from=renamed_from,
    )


@router.get("", response_model=DocumentListResponse)
async def list_documents(
    container: AppContainer = Depends(get_container),
) -> DocumentListResponse:
    rows = container.db.list_documents()
    docs = [DocumentRecord(**row) for row in rows]
    return DocumentListResponse(documents=docs, total=len(docs))


@router.get("/{document_id}/preview", response_model=DocumentPreviewResponse)
async def preview_document(
    document_id: str,
    container: AppContainer = Depends(get_container),
) -> DocumentPreviewResponse:
    doc = container.db.get_document(document_id)
    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Document '{document_id}' not found.",
        )
    chunks = container.db.get_document_chunks(document_id)
    return DocumentPreviewResponse(
        document=DocumentRecord(**doc),
        chunks=[DocumentChunkPreview(**c) for c in chunks],
    )


@router.delete("/{document_id}", response_model=DeleteDocumentResponse)
async def delete_document(
    document_id: str,
    container: AppContainer = Depends(get_container),
) -> DeleteDocumentResponse:
    doc = container.db.get_document(document_id)
    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Document '{document_id}' not found.",
        )

    try:
        container.vector_service.delete_document_vectors(document_id)
    except ExternalServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    stored_path = Path(doc["stored_path"])
    if stored_path.exists():
        stored_path.unlink(missing_ok=True)

    container.db.delete_document(document_id)

    return DeleteDocumentResponse(
        deleted=True,
        document_id=document_id,
        filename=doc["filename"],
        message=f"Deleted '{doc['filename']}' and its vector embeddings.",
    )
