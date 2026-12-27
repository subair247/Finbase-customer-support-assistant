from pathlib import Path
from typing import Any

import fitz  
import pdfplumber
from docx import Document as DocxDocument

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md"}

def _load_pdf(file_path: Path) -> list[dict[str, Any]]:
    """Extract page-level text from PDF using PyMuPDF, appending tables via pdfplumber."""
    pages: list[dict[str, Any]] = []
    pdf_doc = fitz.open(file_path)

    try:
        with pdfplumber.open(file_path) as plumber_pdf:
            for idx, page in enumerate(pdf_doc):
                text = page.get_text("text") or ""

                if idx < len(plumber_pdf.pages):
                    tables = plumber_pdf.pages[idx].extract_tables() or []
                    table_lines: list[str] = []
                    for table in tables:
                        for row in table:
                            cleaned_cells = [
                                (cell or "").replace("\n", " ").strip() for cell in row
                            ]
                            if any(cleaned_cells):
                                table_lines.append(" | ".join(cleaned_cells))
                    if table_lines:
                        text = f"{text}\n\n[TABLE]\n" + "\n".join(table_lines)

                if text.strip():
                    pages.append(
                        {
                            "source": file_path.name,
                            "page": idx + 1,
                            "text": text,
                        }
                    )
    finally:
        pdf_doc.close()

    return pages

def _load_docx(file_path: Path) -> list[dict[str, Any]]:
    """Load paragraphs and tables from a Word (.docx) document."""
    doc = DocxDocument(str(file_path))
    parts = [p.text.strip() for p in doc.paragraphs if p.text.strip()]

    for table in doc.tables:
        for row in table.rows:
            cells = [cell.text.replace("\n", " ").strip() for cell in row.cells]
            if any(cells):
                parts.append(" | ".join(cells))

    full_text = "\n".join(parts)
    if not full_text.strip():
        return []

    return [{"source": file_path.name, "page": 1, "text": full_text}]

def _load_text(file_path: Path) -> list[dict[str, Any]]:
    """Load plain text or Markdown documents."""
    content = file_path.read_text(encoding="utf-8", errors="ignore").strip()
    if not content:
        return []
    return [{"source": file_path.name, "page": 1, "text": content}]

def load_document(file_path: Path) -> list[dict[str, Any]]:
    """Dispatch document loading based on file extension."""
    ext = file_path.suffix.lower()
    if ext == ".pdf":
        return _load_pdf(file_path)
    if ext == ".docx":
        return _load_docx(file_path)
    if ext in {".txt", ".md"}:
        return _load_text(file_path)
    raise ValueError(f"Unsupported file type: {ext}")

def list_supported_files(raw_dir: Path) -> list[Path]:
    """Return sorted list of supported documents in data/raw."""
    if not raw_dir.exists():
        return []
    return sorted(
        p for p in raw_dir.iterdir() if p.is_file() and p.suffix.lower() in SUPPORTED_EXTENSIONS
    )