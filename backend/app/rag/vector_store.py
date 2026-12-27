from pathlib import Path
from typing import Any

import chromadb

from app.config import get_settings
from app.rag.embeddings import embedding_service

settings = get_settings()
COLLECTION_NAME = "finbase_knowledge_base"

class VectorStore:
    """Persistent ChromaDB wrapper with idempotent upsert and cosine similarity."""

    def __init__(self, persist_dir: str | None = None) -> None:
        self.persist_dir = Path(persist_dir or settings.vector_db_path)
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        self._client = chromadb.PersistentClient(path=str(self.persist_dir))
        self._collection = self._client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )

    def count(self) -> int:
        return self._collection.count()

    def delete_by_document(self, document_name: str) -> None:
        self._collection.delete(where={"document": document_name})

    def upsert_chunks(self, chunks: list[dict[str, Any]], batch_size: int = 100) -> None:
        if not chunks:
            return

        for i in range(0, len(chunks), batch_size):
            batch = chunks[i : i + batch_size]
            ids = [c["id"] for c in batch]
            texts = [c["text"] for c in batch]
            metadatas = [c["metadata"] for c in batch]
            embeddings = embedding_service.embed_documents(texts)

            self._collection.upsert(
                ids=ids,
                documents=texts,
                metadatas=metadatas,
                embeddings=embeddings,
            )

    def get_all_chunks(self) -> list[dict[str, Any]]:
        data = self._collection.get(include=["documents", "metadatas"])
        ids = data.get("ids", [])
        docs = data.get("documents", [])
        metas = data.get("metadatas", [])
        return [
            {"id": cid, "text": doc, "metadata": meta or {}}
            for cid, doc, meta in zip(ids, docs, metas)
        ]

    def search(self, query: str, top_k: int = 10) -> list[dict[str, Any]]:
        total = self.count()
        if total == 0:
            return []

        query_embedding = embedding_service.embed_query(query)
        results = self._collection.query(
            query_embeddings=[query_embedding],
            n_results=min(top_k, total),
            include=["documents", "metadatas", "distances"],
        )

        ids = results.get("ids", [[]])[0]
        docs = results.get("documents", [[]])[0]
        metas = results.get("metadatas", [[]])[0]
        distances = results.get("distances", [[]])[0]

        hits: list[dict[str, Any]] = []
        for cid, doc, meta, dist in zip(ids, docs, metas, distances):

            similarity = max(0.0, min(1.0, 1.0 - float(dist)))
            hits.append(
                {
                    "id": cid,
                    "text": doc,
                    "metadata": meta or {},
                    "vector_score": round(similarity, 4),
                    "score": round(similarity, 4),
                }
            )
        return hits

vector_store = VectorStore()