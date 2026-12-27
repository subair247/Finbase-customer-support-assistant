from app.config import get_settings
from app.rag.llm_client import llm_client

settings = get_settings()

_REWRITE_PROMPT = """Rewrite the user's latest question into a clear, standalone search query for a FinBase banking knowledge base.
Resolve pronouns like "it", "that", "they", or "this charge" using the conversation history.
If the question is already standalone, return it unchanged.
Output ONLY the rewritten query text, with no quotes or explanation.

Conversation History:
{history}

Latest Question: {question}
Standalone Query:"""

async def rewrite_query(question: str, history: list[dict[str, str]]) -> str:
    """Rewrite a follow-up question into a standalone retrieval query when history exists."""
    if not settings.enable_query_rewrite or not history:
        return question

    recent = history[-4:]
    history_text = "\n".join(f"{m['role'].capitalize()}: {m['content']}" for m in recent)
    prompt = _REWRITE_PROMPT.format(history=history_text, question=question)

    try:
        rewritten, _ = await llm_client.generate(prompt)
        cleaned = rewritten.strip().strip('"').strip("'")
        return cleaned if cleaned else question
    except Exception:
        return question