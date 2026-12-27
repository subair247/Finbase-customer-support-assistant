import asyncio
import logging
from typing import Awaitable, Callable, TypeVar

from tenacity import (
    before_sleep_log,
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

logger = logging.getLogger("finbase.retry")
T = TypeVar("T")

async def run_with_retry_and_timeout(
    fn: Callable[[], T],
    timeout_seconds: int = 20,
    max_retries: int = 3,
) -> T:
    """Run a blocking call in a thread pool with timeout and exponential backoff."""

    @retry(
        reraise=True,
        stop=stop_after_attempt(max_retries),
        wait=wait_exponential(multiplier=0.8, min=0.5, max=6),
        retry=retry_if_exception_type((TimeoutError, ConnectionError, RuntimeError)),
        before_sleep=before_sleep_log(logger, logging.WARNING),
    )
    async def _wrapped() -> T:
        return await asyncio.wait_for(asyncio.to_thread(fn), timeout=timeout_seconds)

    return await _wrapped()

async def run_async_with_retry(
    coro_fn: Callable[[], Awaitable[T]],
    timeout_seconds: int = 20,
    max_retries: int = 3,
) -> T:
    """Run an async coroutine factory with timeout and exponential backoff."""

    @retry(
        reraise=True,
        stop=stop_after_attempt(max_retries),
        wait=wait_exponential(multiplier=0.8, min=0.5, max=6),
        retry=retry_if_exception_type((TimeoutError, ConnectionError, RuntimeError)),
        before_sleep=before_sleep_log(logger, logging.WARNING),
    )
    async def _wrapped() -> T:
        return await asyncio.wait_for(coro_fn(), timeout=timeout_seconds)

    return await _wrapped()