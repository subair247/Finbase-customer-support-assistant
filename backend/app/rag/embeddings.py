import time

import google.generativeai as genai
from google.api_core.exceptions import ResourceExhausted

from app.config import get_settings
from app.system.cache import embedding_cache

settings = get_settings()
GEMINI_EMBED_MODEL = "models/gemini-embedding-001"

class EmbeddingService:
    """Uses Gemini Embedding API with caching and free-tier rate-limit retry."""

    def __init__(self) -> None:
        self._configured = False

    def _ensure_configured(self) -> None:
        if not settings.llm_api_key:
            raise RuntimeError("LLM_API_KEY is not configured in environment.")
        if not self._configured:
            genai.configure(api_key=settings.llm_api_key)
            self._configured = True

    def _embed_with_retry(self, content, task_type: str, max_attempts: int = 8):
        for attempt in range(1, max_attempts + 1):
            try:
                return genai.embed_content(
                    model=GEMINI_EMBED_MODEL,
                    content=content,
                    task_type=task_type,
                )
            except ResourceExhausted:
                if attempt == max_attempts:
                    raise
                time.sleep(62)

    def embed_query(self, text: str) -> list[float]:
        cached = embedding_cache.get("emb", text)
        if cached is not None:
            return cached

        self._ensure_configured()
        result = self._embed_with_retry(text, task_type="retrieval_query")
        vector = result["embedding"]
        embedding_cache.set("emb", text, vector)
        return vector

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        self._ensure_configured()
        vectors: list[list[float]] = []
        batch_size = 50
        for i in range(0, len(texts), batch_size):
            batch = texts[i : i + batch_size]
            result = self._embed_with_retry(batch, task_type="retrieval_document")
            vectors.extend(result["embedding"])
        return vectors

embedding_service = EmbeddingService()