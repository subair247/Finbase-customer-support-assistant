from threading import Lock

from sentence_transformers import SentenceTransformer

from app.config import get_settings
from app.system.cache import embedding_cache

settings = get_settings()

class EmbeddingService:
    """Lazy-loads SentenceTransformer and caches query embeddings."""

    def __init__(self, model_name: str | None = None) -> None:
        self.model_name = model_name or settings.embedding_model
        self._model: SentenceTransformer | None = None
        self._lock = Lock()

    def _get_model(self) -> SentenceTransformer:
        if self._model is None:
            with self._lock:
                if self._model is None:
                    self._model = SentenceTransformer(self.model_name)
        return self._model

    def embed_query(self, text: str) -> list[float]:
        cached = embedding_cache.get("emb", text)
        if cached is not None:
            return cached

        vector = self._get_model().encode(text, normalize_embeddings=True).tolist()
        embedding_cache.set("emb", text, vector)
        return vector

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        vectors = self._get_model().encode(
            texts,
            batch_size=32,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return [v.tolist() for v in vectors]

embedding_service = EmbeddingService()