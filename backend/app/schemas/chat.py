from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class SourceReference(BaseModel):
    document_id: str
    filename: str
    page: Optional[int] = None
    chunk_id: str
    chunk_index: int = 0
    score: Optional[float] = None
    snippet: str = ""


class ChatMessageSchema(BaseModel):
    id: str
    chat_id: str
    role: str
    content: str
    sources: List[SourceReference] = Field(default_factory=list)
    created_at: datetime


class ChatSessionSummary(BaseModel):
    id: str
    title: str
    document_ids: Optional[List[str]] = None
    message_count: int = 0
    created_at: datetime
    updated_at: datetime


class ChatSessionDetail(BaseModel):
    chat: ChatSessionSummary
    messages: List[ChatMessageSchema]


class ChatListResponse(BaseModel):
    chats: List[ChatSessionSummary]
    total: int


class CreateChatRequest(BaseModel):
    title: Optional[str] = Field(default=None, max_length=120)
    document_ids: Optional[List[str]] = None


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=4000)
    chat_id: Optional[str] = None
    document_ids: Optional[List[str]] = None
    top_k: Optional[int] = Field(default=None, ge=1, le=15)


class ChatResponse(BaseModel):
    chat_id: str
    chat_title: str
    user_message: ChatMessageSchema
    assistant_message: ChatMessageSchema
    sources: List[SourceReference] = Field(default_factory=list)


class DeleteChatResponse(BaseModel):
    deleted: bool
    chat_id: str
    message: str
