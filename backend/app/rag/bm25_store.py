import pickle
import re
from pathlib import Path
from typing import Any

from rank_bm25 import BM25Okapi

from app.config import get_settings

settings = get_settings()
_TOKEN_RE = re.compile(r"[a-z0-9]+")

def _tokenize(text: str) -> list[str]:
    return _TOKEN_RE.findall(text.lower())

class BM25Store:
    """Lightweight BM25 index persisted on disk for exact codes, fees, and terms."""

    def __init__(self, index_path: str | None = None) -> None:
        self.index_path = Path(index_path or settings.bm25_index_path)
        self._chunks: list[dict[str, Any]] = []
        self._bm25: BM25Okapi | None = None
        self._load()

    def _load(self) -> None:
        if not self.index_path.exists():
            return
        try:
            with self.index_path.open("rb") as f:
                payload = pickle.load(f)
            self._chunks = payload.get("chunks", [])
            self._bm25 = payload.get("bm25")
        except Exception:
            self._chunks = []
            self._bm25 = None

    def build_and_save(self, chunks: list[dict[str, Any]]) -> None:
        self._chunks = chunks
        if not chunks:
            self._bm25 = None
            return

        tokenized_corpus = [_tokenize(c["text"]) for c in chunks]
        self._bm25 = BM25Okapi(tokenized_corpus)

        self.index_path.parent.mkdir(parents=True, exist_ok=True)
        with self.index_path.open("wb") as f:
            pickle.dump({"chunks": self._chunks, "bm25": self._bm25}, f)

    def search(self, query: str, top_k: int = 10) -> list[dict[str, Any]]:
        if self._bm25 is None or not self._chunks:
            self._load()
        if self._bm25 is None or not self._chunks:
            return []

        tokens = _tokenize(query)
        if not tokens:
            return []

        scores = self._bm25.get_scores(tokens)
        ranked_indices = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)

        max_score = max(scores) if len(scores) else 0.0
        hits: list[dict[str, Any]] = []
        for idx in ranked_indices[:top_k]:
            raw_score = float(scores[idx])
            if raw_score <= 0.0:
                continue
            chunk = self._chunks[idx]
            norm_score = raw_score / max_score if max_score > 0 else 0.0
            hits.append(
                {
                    "id": chunk["id"],
                    "text": chunk["text"],
                    "metadata": chunk.get("metadata", {}),
                    "bm25_score": round(norm_score, 4),
                    "score": round(norm_score, 4),
                }
            )
        return hits

bm25_store = BM25Store()