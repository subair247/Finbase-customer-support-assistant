import pytest

from app.system.cache import QueryCache
from app.system.retry import run_with_retry_and_timeout


def test_query_cache_normalizes_key():
    cache = QueryCache(maxsize=10, ttl_seconds=60)
    cache.set("chat", "What is min FD?", {"answer": "₹1,000"})
    assert cache.get("chat", "  what is   min fd? ") == {"answer": "₹1,000"}


@pytest.mark.asyncio
async def test_retry_recovers_after_transient_error():
    attempts = {"count": 0}

    def flaky():
        attempts["count"] += 1
        if attempts["count"] < 3:
            raise ConnectionError("Temporary glitch")
        return "ok"

    result = await run_with_retry_and_timeout(flaky, timeout_seconds=5, max_retries=3)
    assert result == "ok"
    assert attempts["count"] == 3