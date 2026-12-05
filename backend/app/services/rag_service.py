from typing import Any, Dict, List, Optional, Tuple

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_google_genai import ChatGoogleGenerativeAI

from app.config import Settings
from app.models.domain import RetrievedChunk
from app.schemas.chat import SourceReference
from app.services.embedding_service import ConfigurationError, ExternalServiceError
from app.services.vector_service import VectorService

KNOWLEDGEGPT_SYSTEM_PROMPT = """You are KnowledgeGPT, an intelligent document question-answering assistant.

Answer user questions using the retrieved document context.

Instructions:
1. Prioritize the provided document context.
2. Do not invent facts or unsupported information.
3. If the answer is not available in the uploaded documents, clearly state that the information could not be found.
4. Provide clear and understandable explanations.
5. Use bullet points when appropriate.
6. Provide concise answers unless the user requests details.
7. Reference the source document and page number wherever possible."""

CONDENSE_QUESTION_PROMPT = """Given the following conversation history and a follow-up question, rewrite the follow-up question into a concise, standalone search query to retrieve relevant passages from uploaded documents. Do not answer the question—only output the standalone search query."""


class RagService:
    """Orchestrates semantic retrieval, context formatting, and Gemini generation."""

    def __init__(
        self,
        settings: Settings,
        vector_service: VectorService,
        llm_override: Optional[BaseChatModel] = None,
    ) -> None:
        self.settings = settings
        self.vector_service = vector_service
        self._llm_override = llm_override

    def _get_llm(self, model_name: Optional[str] = None, temperature: Optional[float] = None) -> BaseChatModel:
        if self._llm_override is not None:
            return self._llm_override

        if not self.settings.is_gemini_configured():
            raise ConfigurationError(
                "GOOGLE_API_KEY is not configured. Please add a valid Gemini API key in backend/.env and restart the backend."
            )

        selected_model = model_name or self.settings.gemini_model
        selected_temp = self.settings.temperature if temperature is None else temperature
        try:
            return ChatGoogleGenerativeAI(
                model=selected_model,
                google_api_key=self.settings.google_api_key,
                temperature=selected_temp,
            )
        except Exception as exc:
            raise ExternalServiceError(
                f"Failed to initialize Gemini model '{selected_model}': {exc}"
            ) from exc

    @staticmethod
    def _extract_text(response: Any) -> str:
        content = getattr(response, "content", response)
        if isinstance(content, str):
            return content.strip()
        if isinstance(content, list):
            parts: List[str] = []
            for item in content:
                if isinstance(item, str):
                    parts.append(item)
                elif isinstance(item, dict) and "text" in item:
                    parts.append(str(item["text"]))
            return "\n".join(parts).strip()
        return str(content).strip()

    def _build_history_messages(
        self, chat_history: List[Dict[str, Any]], max_messages: int = 6
    ) -> List[Any]:
        recent = chat_history[-max_messages:]
        messages: List[Any] = []
        for msg in recent:
            role = msg.get("role")
            text = str(msg.get("content", ""))
            if not text:
                continue
            if role == "user":
                messages.append(HumanMessage(content=text))
            elif role == "assistant":
                messages.append(AIMessage(content=text))
        return messages

    def _contextualize_query(
        self,
        question: str,
        history_messages: List[Any],
        llm: BaseChatModel,
    ) -> str:
        if not history_messages:
            return question
        try:
            prompt = ChatPromptTemplate.from_messages(
                [
                    SystemMessage(content=CONDENSE_QUESTION_PROMPT),
                    MessagesPlaceholder(variable_name="chat_history"),
                    ("human", "{question}"),
                ]
            )
            chain = prompt | llm
            response = chain.invoke(
                {"chat_history": history_messages, "question": question}
            )
            rewritten = self._extract_text(response)
            return rewritten or question
        except Exception:
            # Fall back safely to the original user question
            return question

    @staticmethod
    def _format_context(chunks: List[RetrievedChunk]) -> str:
        formatted_blocks: List[str] = []
        for idx, chunk in enumerate(chunks, start=1):
            location = (
                f"{chunk.filename} – Page {chunk.page}"
                if chunk.page is not None
                else chunk.filename
            )
            formatted_blocks.append(
                f"[Excerpt {idx} | Source: {location}]\n{chunk.content}"
            )
        return "\n\n---\n\n".join(formatted_blocks)

    @staticmethod
    def _build_sources(chunks: List[RetrievedChunk]) -> List[SourceReference]:
        sources: List[SourceReference] = []
        seen_locations = set()
        for chunk in chunks:
            # Deduplicate repeated citations from the exact same document+page while preserving top chunk snippet
            dedup_key = (chunk.document_id, chunk.page, chunk.chunk_id)
            if dedup_key in seen_locations:
                continue
            seen_locations.add(dedup_key)
            snippet = chunk.content.strip().replace("\n", " ")
            if len(snippet) > 220:
                snippet = snippet[:217].rstrip() + "..."
            sources.append(
                SourceReference(
                    document_id=chunk.document_id,
                    filename=chunk.filename,
                    page=chunk.page,
                    chunk_id=chunk.chunk_id,
                    chunk_index=chunk.chunk_index,
                    score=chunk.score,
                    snippet=snippet,
                )
            )
        return sources

    def answer_question(
        self,
        question: str,
        chat_history: Optional[List[Dict[str, Any]]] = None,
        document_ids: Optional[List[str]] = None,
        top_k: Optional[int] = None,
        model_name: Optional[str] = None,
        temperature: Optional[float] = None,
        has_ready_documents: bool = True,
    ) -> Tuple[str, List[SourceReference]]:
        if not has_ready_documents:
            return (
                "No processed documents are currently available in your knowledge base. "
                "Please upload a PDF, DOCX, or TXT document first so I can answer your questions.",
                [],
            )

        llm = self._get_llm(model_name=model_name, temperature=temperature)
        history_messages = self._build_history_messages(chat_history or [])
        search_query = self._contextualize_query(question, history_messages, llm)

        k = top_k or self.settings.retrieval_top_k
        chunks = self.vector_service.similarity_search(
            query=search_query,
            top_k=k,
            document_ids=document_ids,
        )

        if not chunks:
            return (
                "I could not find relevant information in the selected uploaded documents to answer your question.",
                [],
            )

        context_str = self._format_context(chunks)
        qa_prompt = ChatPromptTemplate.from_messages(
            [
                SystemMessage(content=KNOWLEDGEGPT_SYSTEM_PROMPT),
                MessagesPlaceholder(variable_name="chat_history"),
                (
                    "human",
                    "Retrieved Document Context:\n\n{context}\n\n"
                    "User Question: {question}",
                ),
            ]
        )

        try:
            chain = qa_prompt | llm
            response = chain.invoke(
                {
                    "chat_history": history_messages,
                    "context": context_str,
                    "question": question,
                }
            )
            answer_text = self._extract_text(response)
        except Exception as exc:
            raise ExternalServiceError(
                f"Gemini failed to generate a response: {exc}"
            ) from exc

        if not answer_text:
            raise ExternalServiceError(
                "Gemini returned an empty response. Please try again."
            )

        sources = self._build_sources(chunks)
        return answer_text, sources
