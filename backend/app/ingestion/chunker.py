import hashlib
from typing import Any

from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.config import get_settings
from app.ingestion.preprocessor import extract_section_heading

settings = get_settings()

def make_chunk_id(source: str, page: int, chunk_index: int, text: str) -> str:
    """Generate a deterministic ID so re-ingestion updates instead of duplicating."""
    content_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]
    raw_key = f"{source}::p{page}::c{chunk_index}::{content_hash}"
    return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()[:24]

def chunk_pages(
    pages: list[dict[str, Any]],
    chunk_size: int | None = None,
    chunk_overlap: int | None = None,
) -> list[dict[str, Any]]:
    """Split preprocessed pages into overlapping chunks with deterministic IDs."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size or settings.chunk_size,
        chunk_overlap=chunk_overlap or settings.chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    chunks: list[dict[str, Any]] = []
    seen_texts: set[str] = set()

    for page_item in pages:
        split_texts = splitter.split_text(page_item["text"])
        current_section = page_item.get("section", "General")

        for idx, text in enumerate(split_texts):
            normalized = " ".join(text.lower().split())

            if normalized in seen_texts:
                continue
            seen_texts.add(normalized)

            section = extract_section_heading(text, fallback=current_section)
            current_section = section
            chunk_id = make_chunk_id(page_item["source"], page_item["page"], idx, text)

            chunks.append(
                {
                    "id": chunk_id,
                    "text": text,
                    "metadata": {
                        "document": page_item["source"],
                        "page": int(page_item["page"]),
                        "section": section,
                        "category": page_item.get("category", "general"),
                        "policy_code": page_item.get("policy_code", "UNKNOWN"),
                        "chunk_index": idx,
                    },
                }
            )

    return chunks