import time
from typing import Any, AsyncIterator

from app.config import get_settings
from app.rag.hybrid_retriever import hybrid_retrieve
from app.rag.llm_client import llm_client
from app.rag.prompt_templates import build_rag_prompt
from app.rag.query_rewriter import rewrite_query
from app.rag.reranker import reranker_service
from app.schemas import ChatResponse, SourceRef, TokenUsage
from app.system.cache import response_cache
from app.system.cost_tracker import truncate_context_chunks
from app.system.logger import configure_logging, log_event
from app.system.security import (
    detect_prompt_injection,
    sanitize_conversation_id,
    sanitize_input,
)
from app.system.session_state import session_store

settings = get_settings()
logger = configure_logging()

UNANSWERABLE_REPLY = (
    "I couldn't find enough information in FinBase's official policy documents to answer that accurately. "
    "Please verify your question or contact FinBase support at 1800-FIN-BASE (1800-346-2273)."
)
INJECTION_REPLY = (
    "I can only answer FinBase customer support questions based on our official policy documents."
)
REFUSAL_MARKERS = (
    "do not contain this information",
    "do not contain information",
    "don't contain",
    "couldn't find enough information",
    "not contain information",
)


def _is_grounded_answer(answer: str) -> bool:
    lower = answer.lower()
    return not any(marker in lower for marker in REFUSAL_MARKERS)


def _build_sources(chunks: list[dict[str, Any]]) -> list[SourceRef]:
    seen: set[tuple[str, str, int | None]] = set()
    sources: list[SourceRef] = []

    for chunk in chunks:
        meta = chunk.get("metadata", {})
        doc = meta.get("document", "unknown")
        section = meta.get("section", "General")
        page = meta.get("page")
        key = (doc, section, page)
        if key in seen:
            continue
        seen.add(key)
        sources.append(
            SourceRef(
                document=doc,
                section=section,
                page=page,
                policy_code=meta.get("policy_code"),
                score=chunk.get("score"),
            )
        )
    return sources


def _compute_confidence(chunks: list[dict[str, Any]]) -> float:
    if not chunks:
        return 0.0
    scores = [float(c.get("score", 0.0)) for c in chunks]
    top_score = scores[0]
    avg_score = sum(scores) / len(scores)
    return round(max(0.0, min(1.0, 0.7 * top_score + 0.3 * avg_score)), 2)


async def run_rag_chat(
    question: str,
    conversation_id: str | None = None,
    request_id: str | None = None,
) -> ChatResponse:
    """Execute the full guarded, cached, hybrid RAG pipeline."""
    start = time.perf_counter()
    clean_q = sanitize_input(question)
    safe_conv_id = sanitize_conversation_id(conversation_id)
    conv_id = session_store.ensure_conversation_id(safe_conv_id)

    existing = session_store.get_cached_request(conv_id, request_id)
    if existing is not None:
        return existing

    if detect_prompt_injection(clean_q):
        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        log_event(logger, "prompt_injection_blocked", conversation_id=conv_id)
        return ChatResponse(
            answer=INJECTION_REPLY,
            sources=[],
            grounded=False,
            confidence=0.0,
            conversation_id=conv_id,
            latency_ms=latency_ms,
        )

    history = session_store.get_history(conv_id)
    cache_key = clean_q if not history else f"{conv_id}:{clean_q}"
    cached_result: ChatResponse | None = response_cache.get("chat", cache_key)
    if cached_result is not None:
        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        log_event(logger, "chat_cache_hit", conversation_id=conv_id, latency_ms=latency_ms)
        return cached_result.model_copy(
            update={"cached": True, "conversation_id": conv_id, "latency_ms": latency_ms}
        )

    rewritten = await rewrite_query(clean_q, history)
    candidates = hybrid_retrieve(rewritten, candidate_k=settings.candidate_k)
    ranked = reranker_service.rerank(rewritten, candidates, top_k=settings.top_k)
    selected = truncate_context_chunks(ranked, max_tokens=settings.max_context_tokens)

    confidence = _compute_confidence(selected)
    top_score = selected[0].get("score", 0.0) if selected else 0.0

    if not selected or top_score < settings.min_relevance_score:
        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        resp = ChatResponse(
            answer=UNANSWERABLE_REPLY,
            sources=[],
            grounded=False,
            confidence=confidence,
            conversation_id=conv_id,
            rewritten_query=rewritten if rewritten != clean_q else None,
            latency_ms=latency_ms,
        )
        session_store.add_turn(conv_id, clean_q, UNANSWERABLE_REPLY)
        log_event(
            logger,
            "chat_low_relevance",
            conversation_id=conv_id,
            top_score=top_score,
            latency_ms=latency_ms,
        )
        return resp

    prompt = build_rag_prompt(clean_q, selected, history=history)
    try:
        answer, usage = await llm_client.generate(prompt)
    except Exception as exc:
        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        log_event(logger, "llm_error", conversation_id=conv_id, error=str(exc))
        return ChatResponse(
            answer="The assistant is temporarily unavailable while contacting the AI model. Please try again shortly.",
            sources=_build_sources(selected),
            grounded=False,
            confidence=confidence,
            conversation_id=conv_id,
            latency_ms=latency_ms,
        )

    is_grounded = _is_grounded_answer(answer)
    sources = _build_sources(selected) if is_grounded else []
    latency_ms = round((time.perf_counter() - start) * 1000, 2)

    resp = ChatResponse(
        answer=answer,
        sources=sources,
        grounded=is_grounded,
        confidence=confidence,
        conversation_id=conv_id,
        rewritten_query=rewritten if rewritten != clean_q else None,
        cached=False,
        latency_ms=latency_ms,
        usage=usage,
    )

    session_store.add_turn(conv_id, clean_q, answer)
    session_store.save_request_result(conv_id, request_id, resp)
    if not history:
        response_cache.set("chat", cache_key, resp)

    log_event(
        logger,
        "chat_completed",
        conversation_id=conv_id,
        grounded=is_grounded,
        confidence=confidence,
        top_score=top_score,
        sources_count=len(sources),
        input_tokens=usage.input_tokens,
        output_tokens=usage.output_tokens,
        estimated_cost_usd=usage.estimated_cost_usd,
        latency_ms=latency_ms,
    )
    return resp


async def stream_rag_chat(
    question: str,
    conversation_id: str | None = None,
) -> AsyncIterator[dict[str, Any]]:
    """Yield SSE event dicts (token, done, error) for streaming UI responses."""
    start = time.perf_counter()
    clean_q = sanitize_input(question)
    safe_conv_id = sanitize_conversation_id(conversation_id)
    conv_id = session_store.ensure_conversation_id(safe_conv_id)

    if detect_prompt_injection(clean_q):
        yield {"event": "token", "data": INJECTION_REPLY}
        yield {
            "event": "done",
            "data": {
                "sources": [],
                "grounded": False,
                "confidence": 0.0,
                "conversation_id": conv_id,
                "latency_ms": round((time.perf_counter() - start) * 1000, 2),
            },
        }
        return

    history = session_store.get_history(conv_id)
    rewritten = await rewrite_query(clean_q, history)
    candidates = hybrid_retrieve(rewritten, candidate_k=settings.candidate_k)
    ranked = reranker_service.rerank(rewritten, candidates, top_k=settings.top_k)
    selected = truncate_context_chunks(ranked, max_tokens=settings.max_context_tokens)

    confidence = _compute_confidence(selected)
    top_score = selected[0].get("score", 0.0) if selected else 0.0

    if not selected or top_score < settings.min_relevance_score:
        yield {"event": "token", "data": UNANSWERABLE_REPLY}
        session_store.add_turn(conv_id, clean_q, UNANSWERABLE_REPLY)
        yield {
            "event": "done",
            "data": {
                "sources": [],
                "grounded": False,
                "confidence": confidence,
                "conversation_id": conv_id,
                "latency_ms": round((time.perf_counter() - start) * 1000, 2),
            },
        }
        return

    prompt = build_rag_prompt(clean_q, selected, history=history)
    parts: list[str] = []
    async for token in llm_client.stream_generate(prompt):
        parts.append(token)
        yield {"event": "token", "data": token}

    full_answer = "".join(parts).strip()
    is_grounded = _is_grounded_answer(full_answer)
    session_store.add_turn(conv_id, clean_q, full_answer)
    yield {
        "event": "done",
        "data": {
            "sources": [s.model_dump() for s in _build_sources(selected)] if is_grounded else [],
            "grounded": is_grounded,
            "confidence": confidence,
            "conversation_id": conv_id,
            "latency_ms": round((time.perf_counter() - start) * 1000, 2),
            "usage": TokenUsage().model_dump(),
        },
    }