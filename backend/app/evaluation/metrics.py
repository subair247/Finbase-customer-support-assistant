from typing import Any

def precision_at_k(retrieved_docs: list[str], expected_docs: list[str], k: int = 4) -> float:
    if not expected_docs or k <= 0:
        return 0.0
    top_k = retrieved_docs[:k]
    expected_set = set(expected_docs)
    hits = sum(1 for d in top_k if d in expected_set)
    return hits / len(top_k) if top_k else 0.0


def recall_at_k(retrieved_docs: list[str], expected_docs: list[str], k: int = 4) -> float:
    if not expected_docs:
        return 0.0
    top_k_set = set(retrieved_docs[:k])
    expected_set = set(expected_docs)
    hits = sum(1 for d in expected_set if d in top_k_set)
    return hits / len(expected_set)


def reciprocal_rank(retrieved_docs: list[str], expected_docs: list[str]) -> float:
    if not expected_docs:
        return 0.0
    expected_set = set(expected_docs)
    for rank, doc in enumerate(retrieved_docs, start=1):
        if doc in expected_set:
            return 1.0 / rank
    return 0.0


def keyword_hit_rate(answer: str, expected_keywords: list[str]) -> float:
    if not expected_keywords:
        return 1.0
    lower_answer = answer.lower()
    hits = sum(1 for kw in expected_keywords if kw.lower() in lower_answer)
    return hits / len(expected_keywords)


def citation_accuracy(sources: list[dict[str, Any]], expected_docs: list[str]) -> float:
    if not expected_docs:
        return 1.0
    if not sources:
        return 0.0
    expected_set = set(expected_docs)
    cited_docs = [s.get("document", "") for s in sources]
    hits = sum(1 for d in cited_docs if d in expected_set)
    return hits / len(cited_docs)


def aggregate_metrics(rows: list[dict[str, Any]]) -> dict[str, float]:
    answerable = [r for r in rows if r["answerable"]]
    unanswerable = [r for r in rows if not r["answerable"]]

    def _avg(items: list[float]) -> float:
        return round(sum(items) / len(items), 4) if items else 0.0

    hallucinations = sum(
        1 for r in unanswerable if r.get("grounded", False) and not r.get("refused", False)
    )

    return {
        "total_questions": len(rows),
        "precision_at_4": _avg([r["precision_at_4"] for r in answerable]),
        "recall_at_4": _avg([r["recall_at_4"] for r in answerable]),
        "mrr": _avg([r["mrr"] for r in answerable]),
        "answer_correctness": _avg([r["keyword_score"] for r in answerable]),
        "citation_accuracy": _avg([r["citation_accuracy"] for r in answerable]),
        "groundedness_rate": _avg([1.0 if r["grounded"] else 0.0 for r in answerable]),
        "hallucination_rate": round(hallucinations / len(unanswerable), 4) if unanswerable else 0.0,
        "avg_latency_ms": round(_avg([r["latency_ms"] for r in rows]), 2),
    }