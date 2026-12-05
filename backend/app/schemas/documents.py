from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class DocumentRecord(BaseModel):
    id: str
    filename: str
    original_filename: str
    file_type: str
    file_size: int
    page_count: int = 0
    chunk_count: int = 0
    status: str
    error_message: Optional[str] = None
    created_at: datetime


class DocumentUploadResponse(BaseModel):
    document: DocumentRecord
    message: str
    renamed_from: Optional[str] = None


class DocumentListResponse(BaseModel):
    documents: List[DocumentRecord]
    total: int


class DocumentChunkPreview(BaseModel):
    chunk_id: str
    chunk_index: int
    page: Optional[int] = None
    content: str


class DocumentPreviewResponse(BaseModel):
    document: DocumentRecord
    chunks: List[DocumentChunkPreview]


class DeleteDocumentResponse(BaseModel):
    deleted: bool
    document_id: str
    filename: str
    message: str
