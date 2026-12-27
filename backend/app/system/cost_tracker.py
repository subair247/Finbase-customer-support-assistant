from app.config import get_settings
from app.schemas import TokenUsage

settings = get_settings()

def estimate_tokens(text: str) -> int:
    """Lightweight token estimate (~4 characters per token) for budgeting."""
    if not text:
        return 0
    return max(1, len(text) // 4)

def truncate_context_chunks(chunks: list[dict], max_tokens: int | None = None) -> list[dict]:
    """Keep top-ranked chunks up to the configured context token budget."""
    budget = max_tokens or settings.max_context_tokens
    selected: list[dict] = []
    used = 0

    for chunk in chunks:
        tokens = estimate_tokens(chunk.get("text", ""))
        if selected and used + tokens > budget:
            break
        selected.append(chunk)
        used += tokens

    return selected

def calculate_usage(input_tokens: int, output_tokens: int) -> TokenUsage:
    """Compute estimated USD cost from input/output token counts."""
    cost = (
        (input_tokens / 1_000_000) * settings.input_cost_per_million
        + (output_tokens / 1_000_000) * settings.output_cost_per_million
    )
    return TokenUsage(
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        estimated_cost_usd=round(cost, 6),
    )