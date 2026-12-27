from collections import defaultdict, deque
from threading import Lock
from typing import Any
from uuid import uuid4

from cachetools import TTLCache

from app.config import get_settings

settings = get_settings()

class SessionStateStore:
    """Stores isolated per-conversation history and deduplicates retried requests."""

    def __init__(self, max_turns: int = 6, dedup_ttl_seconds: int = 120) -> None:
        self._max_messages = max_turns * 2
        self._history: dict[str, deque[dict[str, str]]] = defaultdict(
            lambda: deque(maxlen=self._max_messages)
        )
        self._idempotency_cache: TTLCache[str, Any] = TTLCache(
            maxsize=512,
            ttl=dedup_ttl_seconds,
        )
        self._lock = Lock()

    def ensure_conversation_id(self, conversation_id: str | None) -> str:
        return conversation_id or str(uuid4())

    def get_history(self, conversation_id: str) -> list[dict[str, str]]:
        with self._lock:
            return list(self._history.get(conversation_id, []))

    def add_turn(self, conversation_id: str, question: str, answer: str) -> None:
        with self._lock:
            buf = self._history[conversation_id]
            buf.append({"role": "user", "content": question})
            buf.append({"role": "assistant", "content": answer})

    def get_cached_request(self, conversation_id: str, request_id: str | None) -> Any | None:
        if not request_id:
            return None
        key = f"{conversation_id}:{request_id}"
        with self._lock:
            return self._idempotency_cache.get(key)

    def save_request_result(
        self, conversation_id: str, request_id: str | None, result: Any
    ) -> None:
        if not request_id:
            return
        key = f"{conversation_id}:{request_id}"
        with self._lock:
            self._idempotency_cache[key] = result

session_store = SessionStateStore(max_turns=settings.max_history_turns)