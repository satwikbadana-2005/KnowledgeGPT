from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status

from app.dependencies import AppContainer, get_container
from app.schemas.chat import (
    ChatListResponse,
    ChatMessageSchema,
    ChatRequest,
    ChatResponse,
    ChatSessionDetail,
    ChatSessionSummary,
    CreateChatRequest,
    DeleteChatResponse,
    SourceReference,
)
from app.services.embedding_service import ConfigurationError, ExternalServiceError

router = APIRouter(prefix="/api", tags=["Chat"])


def _derive_chat_title(question: str) -> str:
    cleaned = " ".join(question.strip().split())
    if len(cleaned) <= 52:
        return cleaned or "New Chat"
    return cleaned[:49].rstrip() + "..."


@router.post("/chat", response_model=ChatResponse)
async def send_chat_message(
    payload: ChatRequest,
    container: AppContainer = Depends(get_container),
) -> ChatResponse:
    question = payload.question.strip()
    if not question:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Question cannot be empty.",
        )

    # Resolve or create chat session
    chat = None
    if payload.chat_id:
        chat = container.db.get_chat(payload.chat_id)
        if not chat:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Chat session '{payload.chat_id}' not found.",
            )
    else:
        chat = container.db.create_chat(
            title=_derive_chat_title(question),
            document_ids=payload.document_ids,
        )

    # Determine document scope for retrieval (request override > chat-bound scope > all docs)
    effective_doc_ids: Optional[List[str]] = (
        payload.document_ids
        if payload.document_ids is not None
        else chat.get("document_ids")
    )

    # Persist chat document scope if newly provided
    if payload.document_ids is not None and payload.chat_id:
        container.db.update_chat_metadata(
            chat_id=chat["id"],
            document_ids=payload.document_ids if payload.document_ids else None,
            update_document_ids=True,
        )

    # Fetch existing conversation history BEFORE adding the current turn
    history = container.db.get_chat_messages(chat["id"])
    has_ready_docs = container.db.count_ready_documents() > 0

    try:
        answer_text, sources = container.rag_service.answer_question(
            question=question,
            chat_history=history,
            document_ids=effective_doc_ids or None,
            top_k=payload.top_k,
            has_ready_documents=has_ready_docs,
        )
    except ConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=exc.message
        ) from exc
    except ExternalServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    # Persist user and assistant messages after successful generation
    user_msg = container.db.add_message(
        chat_id=chat["id"],
        role="user",
        content=question,
        sources=[],
    )
    serialized_sources = [src.model_dump() for src in sources]
    assistant_msg = container.db.add_message(
        chat_id=chat["id"],
        role="assistant",
        content=answer_text,
        sources=serialized_sources,
    )

    chat_title = chat["title"]
    if chat_title == "New Chat" and len(history) == 0:
        chat_title = _derive_chat_title(question)
        container.db.update_chat_metadata(chat_id=chat["id"], title=chat_title)

    return ChatResponse(
        chat_id=chat["id"],
        chat_title=chat_title,
        user_message=ChatMessageSchema(**user_msg),
        assistant_message=ChatMessageSchema(
            **{
                **assistant_msg,
                "sources": [SourceReference(**s) for s in serialized_sources],
            }
        ),
        sources=sources,
    )


@router.post(
    "/chats",
    response_model=ChatSessionSummary,
    status_code=status.HTTP_201_CREATED,
)
async def create_chat(
    payload: Optional[CreateChatRequest] = None,
    container: AppContainer = Depends(get_container),
) -> ChatSessionSummary:
    title = (payload.title.strip() if payload and payload.title else None) or "New Chat"
    doc_ids = payload.document_ids if payload else None
    chat = container.db.create_chat(title=title, document_ids=doc_ids)
    return ChatSessionSummary(**chat)


@router.get("/chats", response_model=ChatListResponse)
async def list_chats(
    container: AppContainer = Depends(get_container),
) -> ChatListResponse:
    rows = container.db.list_chats()
    chats = [ChatSessionSummary(**row) for row in rows]
    return ChatListResponse(chats=chats, total=len(chats))


@router.get("/chats/{chat_id}", response_model=ChatSessionDetail)
async def get_chat_detail(
    chat_id: str,
    container: AppContainer = Depends(get_container),
) -> ChatSessionDetail:
    chat = container.db.get_chat(chat_id)
    if not chat:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Chat session '{chat_id}' not found.",
        )
    messages = container.db.get_chat_messages(chat_id)
    return ChatSessionDetail(
        chat=ChatSessionSummary(**chat),
        messages=[ChatMessageSchema(**m) for m in messages],
    )


@router.delete("/chats/{chat_id}", response_model=DeleteChatResponse)
async def delete_chat(
    chat_id: str,
    container: AppContainer = Depends(get_container),
) -> DeleteChatResponse:
    deleted = container.db.delete_chat(chat_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Chat session '{chat_id}' not found.",
        )
    return DeleteChatResponse(
        deleted=True,
        chat_id=chat_id,
        message="Chat session deleted.",
    )


@router.delete("/chats")
async def clear_all_chats(
    container: AppContainer = Depends(get_container),
) -> dict:
    count = container.db.delete_all_chats()
    return {"cleared": True, "deleted_count": count}
