import hashlib
import json
from pathlib import Path
from typing import Any

from app.config import get_settings
from app.ingestion.chunker import chunk_pages
from app.ingestion.loader import list_supported_files, load_document
from app.ingestion.preprocessor import preprocess_pages
from app.rag.bm25_store import bm25_store
from app.rag.vector_store import vector_store
from app.system.logger import configure_logging, log_event

settings = get_settings()
logger = configure_logging()

def _file_sha256(file_path: Path) -> str:
    h = hashlib.sha256()
    with file_path.open("rb") as f:
        for block in iter(lambda: f.read(65536), b""):
            h.update(block)
    return h.hexdigest()

def _load_manifest(manifest_path: Path) -> dict[str, str]:
    if not manifest_path.exists():
        return {}
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except json.JSONDecodeError:
        return {}

def _save_manifest(manifest_path: Path, manifest: dict[str, str]) -> None:
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8")

def run_ingestion_pipeline(force: bool = False) -> dict[str, Any]:
    """Ingest documents idempotently using SHA-256 file hashes and deterministic chunk IDs."""
    raw_dir = Path(settings.data_raw_dir)
    processed_dir = Path(settings.data_processed_dir)
    manifest_path = Path(settings.manifest_path)

    processed_dir.mkdir(parents=True, exist_ok=True)
    files = list_supported_files(raw_dir)
    if not files:
        return {
            "status": "no_files",
            "message": f"No supported documents found in {raw_dir}",
            "files_processed": 0,
            "files_skipped": 0,
            "chunks_upserted": 0,
        }

    manifest = {} if force else _load_manifest(manifest_path)
    files_processed = 0
    files_skipped = 0
    total_upserted = 0

    for file_path in files:
        file_hash = _file_sha256(file_path)
        if not force and manifest.get(file_path.name) == file_hash:
            files_skipped += 1
            continue

        raw_pages = load_document(file_path)
        cleaned_pages = preprocess_pages(raw_pages)
        chunks = chunk_pages(cleaned_pages)

        snapshot_path = processed_dir / f"{file_path.stem}.json"
        snapshot_path.write_text(
            json.dumps(cleaned_pages, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        vector_store.delete_by_document(file_path.name)
        vector_store.upsert_chunks(chunks)

        manifest[file_path.name] = file_hash
        files_processed += 1
        total_upserted += len(chunks)

        log_event(
            logger,
            "document_ingested",
            document=file_path.name,
            pages=len(cleaned_pages),
            chunks=len(chunks),
            forced=force,
        )

    _save_manifest(manifest_path, manifest)

    if files_processed > 0 or not Path(settings.bm25_index_path).exists():
        all_chunks = vector_store.get_all_chunks()
        bm25_store.build_and_save(all_chunks)

    return {
        "status": "completed",
        "message": f"Processed {files_processed} file(s), skipped {files_skipped} unchanged file(s).",
        "files_processed": files_processed,
        "files_skipped": files_skipped,
        "chunks_upserted": total_upserted,
    }