import hashlib
from threading import Lock
from typing import Any

from cachetools import TTLCache

from app.config import get_settings

class QueryCache:
    """Thread-safe in-memory TTL cache for RAG responses and embeddings."""

    def __init__(self, maxsize: int = 256, ttl_seconds: int = 600) -> None:
        self._cache: TTLCache[str, Any] = TTLCache(maxsize=maxsize, ttl=ttl_seconds)
        self._lock = Lock()

    @staticmethod
    def make_key(namespace: str, text: str) -> str:
        normalized = " ".join(text.strip().lower().split())
        digest = hashlib.sha256(f"{namespace}:{normalized}".encode("utf-8")).hexdigest()
        return digest

    def get(self, namespace: str, text: str) -> Any | None:
        key = self.make_key(namespace, text)
        with self._lock:
            return self._cache.get(key)

    def set(self, namespace: str, text: str, value: Any) -> None:
        key = self.make_key(namespace, text)
        with self._lock:
            self._cache[key] = value

    def clear(self) -> None:
        with self._lock:
            self._cache.clear()

_settings = get_settings()
response_cache = QueryCache(
    maxsize=_settings.cache_max_size,
    ttl_seconds=_settings.cache_ttl_seconds,
)
embedding_cache = QueryCache(
    maxsize=_settings.cache_max_size * 2,
    ttl_seconds=_settings.cache_ttl_seconds * 2,
)