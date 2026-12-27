import google.generativeai as genai

from app.config import get_settings
from app.system.cache import embedding_cache

settings = get_settings()
GEMINI_EMBED_MODEL = "models/gemini-embedding-001"

class EmbeddingService:
    """Uses Gemini Embedding API for low-memory cloud deployment, with caching."""

    def __init__(self) -> None:
        self._configured = False

    def _ensure_configured(self) -> None:
        if not settings.llm_api_key:
            raise RuntimeError("LLM_API_KEY is not configured in environment.")
        if not self._configured:
            genai.configure(api_key=settings.llm_api_key)
            self._configured = True

    def embed_query(self, text: str) -> list[float]:
        cached = embedding_cache.get("emb", text)
        if cached is not None:
            return cached

        self._ensure_configured()
        result = genai.embed_content(
            model=GEMINI_EMBED_MODEL,
            content=text,
            task_type="retrieval_query",
        )
        vector = result["embedding"]
        embedding_cache.set("emb", text, vector)
        return vector

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        self._ensure_configured()
        vectors: list[list[float]] = []
        for i in range(0, len(texts), 50):
            batch = texts[i : i + 50]
            result = genai.embed_content(
                model=GEMINI_EMBED_MODEL,
                content=batch,
                task_type="retrieval_document",
            )
            vectors.extend(result["embedding"])
        return vectors

embedding_service = EmbeddingService()