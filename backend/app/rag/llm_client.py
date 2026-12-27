from typing import AsyncIterator

import google.generativeai as genai

from app.config import get_settings
from app.schemas import TokenUsage
from app.system.cost_tracker import calculate_usage, estimate_tokens
from app.system.retry import run_with_retry_and_timeout

settings = get_settings()

class GeminiClient:
    """Thin Gemini API wrapper with timeout, exponential backoff, and token tracking."""

    def __init__(self) -> None:
        self._configured = False

    def _ensure_configured(self) -> genai.GenerativeModel:
        if not settings.llm_api_key:
            raise RuntimeError("LLM_API_KEY is not configured in environment.")
        if not self._configured:
            genai.configure(api_key=settings.llm_api_key)
            self._configured = True
        return genai.GenerativeModel(settings.llm_model)

    def _generate_sync(self, prompt: str) -> tuple[str, TokenUsage]:
        model = self._ensure_configured()
        response = model.generate_content(prompt)
        text = (response.text or "").strip()

        usage_meta = getattr(response, "usage_metadata", None)
        if usage_meta:
            in_tokens = int(getattr(usage_meta, "prompt_token_count", 0) or 0)
            out_tokens = int(getattr(usage_meta, "candidates_token_count", 0) or 0)
        else:
            in_tokens = estimate_tokens(prompt)
            out_tokens = estimate_tokens(text)

        return text, calculate_usage(in_tokens, out_tokens)

    async def generate(self, prompt: str) -> tuple[str, TokenUsage]:
        return await run_with_retry_and_timeout(
            lambda: self._generate_sync(prompt),
            timeout_seconds=settings.llm_timeout_seconds,
            max_retries=settings.llm_max_retries,
        )

    async def stream_generate(self, prompt: str) -> AsyncIterator[str]:
        """Yield answer text chunks using Gemini streaming API."""
        model = self._ensure_configured()
        stream = model.generate_content(prompt, stream=True)
        for chunk in stream:
            piece = getattr(chunk, "text", None)
            if piece:
                yield piece

llm_client = GeminiClient()