from pathlib import Path
import zlib

from docx import Document as DocxDocument
import pytest

from app.services.document_service import DocumentService, DocumentValidationError
from app.utils.text_processing import disambiguate_filename


def build_minimal_pdf(pages_text: list[str]) -> bytes:
    """Create a minimal valid multi-page PDF without external PDF writer deps."""
    objects: list[bytes] = []

    # 1: Catalog, 2: Pages
    objects.append(b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n")

    page_obj_nums = []
    next_obj_num = 3
    page_entries = []

    for text in pages_text:
        page_num = next_obj_num
        content_num = next_obj_num + 1
        font_num = next_obj_num + 2
        next_obj_num += 3
        page_obj_nums.append(page_num)

        escaped = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        stream_data = f"BT /F1 12 Tf 72 720 Td ({escaped}) Tj ET".encode("latin-1")
        compressed = zlib.compress(stream_data)

        page_entries.append(
            f"{page_num} 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Contents {content_num} 0 R /Resources << /Font << /F1 {font_num} 0 R >> >> >>\nendobj\n".encode(
                "latin-1"
            )
        )
        page_entries.append(
            f"{content_num} 0 obj\n<< /Length {len(compressed)} /Filter /FlateDecode >>\nstream\n".encode(
                "latin-1"
            )
            + compressed
            + b"\nendstream\nendobj\n"
        )
        page_entries.append(
            f"{font_num} 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n".encode(
                "latin-1"
            )
        )

    kids = " ".join(f"{n} 0 R" for n in page_obj_nums)
    objects.append(
        f"2 0 obj\n<< /Type /Pages /Kids [{kids}] /Count {len(page_obj_nums)} >>\nendobj\n".encode(
            "latin-1"
        )
    )
    objects.extend(page_entries)

    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(pdf))
        pdf.extend(obj)

    xref_pos = len(pdf)
    pdf.extend(f"xref\n0 {len(offsets)}\n".encode("latin-1"))
    pdf.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        pdf.extend(f"{off:010d} 00000 n \n".encode("latin-1"))

    pdf.extend(
        f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode(
            "latin-1"
        )
    )
    return bytes(pdf)


def test_validate_upload_rejects_invalid_files():
    svc = DocumentService()
    max_bytes = 5 * 1024 * 1024

    with pytest.raises(DocumentValidationError, match="Unsupported file type"):
        svc.validate_upload("malware.exe", b"MZ...", max_bytes)

    with pytest.raises(DocumentValidationError, match="empty"):
        svc.validate_upload("notes.txt", b"", max_bytes)

    with pytest.raises(DocumentValidationError, match="maximum allowed size"):
        svc.validate_upload("big.txt", b"a" * (max_bytes + 1), max_bytes)

    with pytest.raises(DocumentValidationError, match="PDF header"):
        svc.validate_upload("fake.pdf", b"not actually a pdf", max_bytes)


def test_extract_pdf_preserves_page_metadata(tmp_path: Path):
    svc = DocumentService()
    pdf_bytes = build_minimal_pdf(
        [
            "KnowledgeGPT architecture uses LangChain and ChromaDB.",
            "Page two discusses Gemini embeddings and citations.",
        ]
    )
    pdf_path = tmp_path / "sample.pdf"
    pdf_path.write_bytes(pdf_bytes)

    assert svc.validate_upload("sample.pdf", pdf_bytes, 10_000_000) == "pdf"
    sections, page_count = svc.extract_sections(pdf_path, "pdf")
    assert page_count == 2
    assert len(sections) == 2
    assert sections[0].page == 1
    assert "LangChain" in sections[0].content
    assert sections[1].page == 2
    assert "Gemini embeddings" in sections[1].content

    lc_chunks, db_chunks = svc.create_chunks(
        sections=sections,
        document_id="doc-1",
        filename="sample.pdf",
        chunk_size=1000,
        chunk_overlap=200,
    )
    assert len(lc_chunks) == 2
    assert lc_chunks[0].metadata["page"] == 1
    assert lc_chunks[1].metadata["page"] == 2
    assert db_chunks[0]["chunk_id"] == "doc-1_chunk_0"


def test_extract_docx_and_txt(tmp_path: Path):
    svc = DocumentService()

    docx_path = tmp_path / "spec.docx"
    doc = DocxDocument()
    doc.add_paragraph("KnowledgeGPT supports DOCX paragraphs.")
    table = doc.add_table(rows=1, cols=2)
    table.rows[0].cells[0].text = "Metric"
    table.rows[0].cells[1].text = "99.5%"
    doc.save(str(docx_path))

    docx_bytes = docx_path.read_bytes()
    assert svc.validate_upload("spec.docx", docx_bytes, 10_000_000) == "docx"
    sections, _ = svc.extract_sections(docx_path, "docx")
    assert "DOCX paragraphs" in sections[0].content
    assert "Metric | 99.5%" in sections[0].content

    txt_path = tmp_path / "notes.txt"
    txt_path.write_text("   First line.\n\n\nSecond line.  ", encoding="utf-8")
    txt_sections, _ = svc.extract_sections(txt_path, "txt")
    assert txt_sections[0].content == "First line.\n\nSecond line."


def test_disambiguate_duplicate_filenames():
    existing = ["Report.pdf", "Report (2).pdf"]
    assert disambiguate_filename("report.pdf", existing) == "report (3).pdf"
    assert disambiguate_filename("unique.pdf", existing) == "unique.pdf"
