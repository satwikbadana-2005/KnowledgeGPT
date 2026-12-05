import io
from pathlib import Path
from typing import Dict, List, Tuple
import zipfile

from docx import Document as DocxDocument
from langchain_core.documents import Document as LangChainDocument
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

from app.models.domain import ExtractedSection
from app.utils.text_processing import clean_extracted_text

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}


class DocumentValidationError(Exception):
    """Raised when an uploaded file fails validation or text extraction."""

    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class DocumentService:
    """Validates, extracts, and chunks PDF, DOCX, and TXT documents."""

    def validate_upload(
        self,
        filename: str,
        content: bytes,
        max_file_size_bytes: int,
    ) -> str:
        """Validate filename, extension, file size, and basic file signature."""
        if not filename or not filename.strip():
            raise DocumentValidationError("Filename cannot be empty.")

        ext = Path(filename).suffix.lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise DocumentValidationError(
                f"Unsupported file type '{ext or 'unknown'}'. Allowed formats: PDF, DOCX, TXT."
            )

        if not content:
            raise DocumentValidationError("The uploaded file is empty (0 bytes).")

        if len(content) > max_file_size_bytes:
            max_mb = max_file_size_bytes // (1024 * 1024)
            raise DocumentValidationError(
                f"File exceeds the maximum allowed size of {max_mb} MB.",
                status_code=413,
            )

        if ext == ".pdf" and not content.lstrip().startswith(b"%PDF"):
            raise DocumentValidationError(
                "Invalid PDF file: missing PDF header signature."
            )

        if ext == ".docx":
            try:
                with zipfile.ZipFile(io.BytesIO(content)) as zf:
                    if "word/document.xml" not in zf.namelist():
                        raise DocumentValidationError(
                            "Invalid DOCX file: missing word/document.xml."
                        )
            except zipfile.BadZipFile as exc:
                raise DocumentValidationError(
                    "Invalid or corrupted DOCX file."
                ) from exc

        return ext.lstrip(".")

    def extract_sections(
        self, file_path: Path, file_type: str
    ) -> Tuple[List[ExtractedSection], int]:
        """Extract cleaned text sections and total page count from a stored file."""
        if file_type == "pdf":
            return self._extract_pdf(file_path)
        if file_type == "docx":
            return self._extract_docx(file_path)
        if file_type == "txt":
            return self._extract_txt(file_path)
        raise DocumentValidationError(f"Unsupported file type: {file_type}")

    def _extract_pdf(self, file_path: Path) -> Tuple[List[ExtractedSection], int]:
        try:
            reader = PdfReader(str(file_path))
        except Exception as exc:
            raise DocumentValidationError(
                f"Unable to read PDF file: {exc}"
            ) from exc

        if reader.is_encrypted:
            try:
                decrypt_result = reader.decrypt("")
                if decrypt_result == 0:
                    raise DocumentValidationError(
                        "Password-protected PDFs are not supported."
                    )
            except DocumentValidationError:
                raise
            except Exception as exc:
                raise DocumentValidationError(
                    "Unable to decrypt PDF file."
                ) from exc

        total_pages = len(reader.pages)
        sections: List[ExtractedSection] = []
        for idx, page in enumerate(reader.pages, start=1):
            try:
                raw_text = page.extract_text() or ""
            except Exception:
                raw_text = ""
            cleaned = clean_extracted_text(raw_text)
            if cleaned:
                sections.append(ExtractedSection(content=cleaned, page=idx))

        if not sections:
            raise DocumentValidationError(
                "No extractable text was found in this PDF. If it is a scanned image PDF, OCR is required."
            )

        return sections, total_pages

    def _extract_docx(self, file_path: Path) -> Tuple[List[ExtractedSection], int]:
        try:
            doc = DocxDocument(str(file_path))
        except Exception as exc:
            raise DocumentValidationError(
                f"Unable to read DOCX file: {exc}"
            ) from exc

        blocks: List[str] = []
        for paragraph in doc.paragraphs:
            text = clean_extracted_text(paragraph.text)
            if text:
                blocks.append(text)

        for table in doc.tables:
            for row in table.rows:
                row_cells = [
                    clean_extracted_text(cell.text)
                    for cell in row.cells
                    if clean_extracted_text(cell.text)
                ]
                if row_cells:
                    blocks.append(" | ".join(row_cells))

        combined = clean_extracted_text("\n\n".join(blocks))
        if not combined:
            raise DocumentValidationError(
                "No extractable text was found in this DOCX document."
            )

        return [ExtractedSection(content=combined, page=None)], 1

    def _extract_txt(self, file_path: Path) -> Tuple[List[ExtractedSection], int]:
        raw_bytes = file_path.read_bytes()
        decoded = None
        for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
            try:
                decoded = raw_bytes.decode(encoding)
                break
            except UnicodeDecodeError:
                continue

        if decoded is None:
            decoded = raw_bytes.decode("utf-8", errors="replace")

        cleaned = clean_extracted_text(decoded)
        if not cleaned:
            raise DocumentValidationError(
                "The text document contains no readable content."
            )

        return [ExtractedSection(content=cleaned, page=None)], 1

    def create_chunks(
        self,
        sections: List[ExtractedSection],
        document_id: str,
        filename: str,
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
    ) -> Tuple[List[LangChainDocument], List[Dict]]:
        """Split extracted sections into LangChain Documents and SQLite chunk records."""
        effective_overlap = min(chunk_overlap, max(0, chunk_size - 50))
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=effective_overlap,
            separators=["\n\n", "\n", ". ", " ", ""],
            length_function=len,
        )

        lc_docs: List[LangChainDocument] = []
        db_chunks: List[Dict] = []
        chunk_index = 0

        for section in sections:
            split_texts = splitter.split_text(section.content)
            for text in split_texts:
                cleaned_chunk = text.strip()
                if not cleaned_chunk:
                    continue
                chunk_id = f"{document_id}_chunk_{chunk_index}"
                # Chroma metadata rejects None; use 0 when page number is unavailable
                chroma_page = section.page if section.page is not None else 0
                lc_docs.append(
                    LangChainDocument(
                        page_content=cleaned_chunk,
                        metadata={
                            "chunk_id": chunk_id,
                            "document_id": document_id,
                            "filename": filename,
                            "page": chroma_page,
                            "chunk_index": chunk_index,
                        },
                    )
                )
                db_chunks.append(
                    {
                        "chunk_id": chunk_id,
                        "document_id": document_id,
                        "chunk_index": chunk_index,
                        "page": section.page,
                        "content": cleaned_chunk,
                    }
                )
                chunk_index += 1

        if not lc_docs:
            raise DocumentValidationError(
                "Document text could not be split into valid chunks."
            )

        return lc_docs, db_chunks
