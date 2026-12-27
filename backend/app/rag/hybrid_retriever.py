from typing import Any

from app.config import get_settings
from app.rag.bm25_store import bm25_store
from app.rag.vector_store import vector_store

settings = get_settings()

def hybrid_retrieve(query: str, candidate_k: int | None = None, rrf_k: int = 60) -> list[dict[str, Any]]:
    """Combine dense vector and BM25 keyword results using Reciprocal Rank Fusion (RRF)."""
    k = candidate_k or settings.candidate_k
    vec_hits = vector_store.search(query, top_k=k)
    bm25_hits = bm25_store.search(query, top_k=k)

    merged: dict[str, dict[str, Any]] = {}

    for rank, hit in enumerate(vec_hits, start=1):
        cid = hit["id"]
        merged[cid] = {
            **hit,
            "rrf_score": 1.0 / (rrf_k + rank),
            "vector_score": hit.get("vector_score", 0.0),
            "bm25_score": 0.0,
        }

    for rank, hit in enumerate(bm25_hits, start=1):
        cid = hit["id"]
        rrf_add = 1.0 / (rrf_k + rank)
        if cid in merged:
            merged[cid]["rrf_score"] += rrf_add
            merged[cid]["bm25_score"] = hit.get("bm25_score", 0.0)
        else:
            merged[cid] = {
                **hit,
                "rrf_score": rrf_add,
                "vector_score": 0.0,
                "bm25_score": hit.get("bm25_score", 0.0),
            }

    if not merged:
        return []

    max_rrf = max(item["rrf_score"] for item in merged.values()) or 1.0
    results = list(merged.values())
    for item in results:
        
        rrf_norm = item["rrf_score"] / max_rrf
        vec_sim = item.get("vector_score", 0.0)
        item["score"] = round(max(vec_sim, 0.65 * rrf_norm + 0.35 * vec_sim), 4)

    results.sort(key=lambda x: x["rrf_score"], reverse=True)
    return results[:k]