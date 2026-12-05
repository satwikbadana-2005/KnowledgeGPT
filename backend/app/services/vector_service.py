from typing import List, Optional

import chromadb
from langchain_chroma import Chroma
from langchain_core.documents import Document as LangChainDocument
from langchain_core.embeddings import Embeddings

from app.config import Settings
from app.models.domain import RetrievedChunk
from app.services.embedding_service import EmbeddingService, ExternalServiceError

COLLECTION_NAME = "knowledgegpt_documents"


class VectorService:
    """Manages persistent ChromaDB storage and similarity retrieval."""

    def __init__(
        self,
        settings: Settings,
        embedding_service: EmbeddingService,
        client: Optional[chromadb.ClientAPI] = None,
    ) -> None:
        self.settings = settings
        self.embedding_service = embedding_service
        try:
            self._client = client or chromadb.PersistentClient(
                path=str(settings.chroma_path)
            )
        except Exception as exc:
            raise ExternalServiceError(
                f"Failed to connect to ChromaDB at {settings.chroma_path}: {exc}",
                status_code=503,
            ) from exc

    def _get_vector_store(
        self, embeddings: Optional[Embeddings] = None
    ) -> Chroma:
        emb = embeddings or self.embedding_service.get_embeddings()
        return Chroma(
            client=self._client,
            collection_name=COLLECTION_NAME,
            embedding_function=emb,
            collection_metadata={"hnsw:space": "cosine"},
        )

    def _get_collection(self):
        return self._client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )

    def is_connected(self) -> bool:
        try:
            self._client.heartbeat()
            return True
        except Exception:
            return False

    def total_vectors(self) -> int:
        try:
            return self._get_collection().count()
        except Exception:
            return 0

    def add_chunks(
        self,
        chunks: List[LangChainDocument],
        embeddings: Optional[Embeddings] = None,
    ) -> int:
        if not chunks:
            return 0
        try:
            store = self._get_vector_store(embeddings=embeddings)
            ids = [str(chunk.metadata["chunk_id"]) for chunk in chunks]
            store.add_documents(documents=chunks, ids=ids)
            return len(ids)
        except Exception as exc:
            raise ExternalServiceError(
                f"Failed to generate embeddings or store vectors in ChromaDB: {exc}"
            ) from exc

    def delete_document_vectors(self, document_id: str) -> None:
        try:
            collection = self._get_collection()
            collection.delete(where={"document_id": document_id})
        except Exception as exc:
            raise ExternalServiceError(
                f"Failed to remove vectors for document '{document_id}': {exc}"
            ) from exc

    def similarity_search(
        self,
        query: str,
        top_k: int = 5,
        document_ids: Optional[List[str]] = None,
        embeddings: Optional[Embeddings] = None,
    ) -> List[RetrievedChunk]:
        if self.total_vectors() == 0:
            return []

        where_filter = None
        if document_ids:
            if len(document_ids) == 1:
                where_filter = {"document_id": document_ids[0]}
            else:
                where_filter = {"document_id": {"$in": document_ids}}

        try:
            store = self._get_vector_store(embeddings=embeddings)
            results = store.similarity_search_with_score(
                query=query,
                k=top_k,
                filter=where_filter,
            )
        except Exception as exc:
            raise ExternalServiceError(
                f"Failed during ChromaDB similarity retrieval: {exc}"
            ) from exc

        retrieved: List[RetrievedChunk] = []
        for doc, distance in results:
            meta = doc.metadata or {}
            raw_page = meta.get("page")
            page = int(raw_page) if isinstance(raw_page, (int, float)) and raw_page > 0 else None
            # Convert cosine distance (0 = identical, 2 = opposite) into a bounded [0, 1] score
            score = (
                round(max(0.0, min(1.0, 1.0 - float(distance))), 4)
                if distance is not None
                else None
            )
            retrieved.append(
                RetrievedChunk(
                    chunk_id=str(meta.get("chunk_id", "")),
                    document_id=str(meta.get("document_id", "")),
                    filename=str(meta.get("filename", "Unknown Document")),
                    content=doc.page_content,
                    page=page,
                    chunk_index=int(meta.get("chunk_index", 0)),
                    score=score,
                )
            )
        return retrieved
