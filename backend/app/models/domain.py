from dataclasses import dataclass
from typing import Optional


@dataclass
class ExtractedSection:
    """A logical page or section extracted from a document."""

    content: str
    page: Optional[int] = None


@dataclass
class RetrievedChunk:
    """A document chunk retrieved from the vector database."""

    chunk_id: str
    document_id: str
    filename: str
    content: str
    page: Optional[int] = None
    chunk_index: int = 0
    score: Optional[float] = None
