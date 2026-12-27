import asyncio
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import get_settings
from app.evaluation.metrics import (
    aggregate_metrics,
    citation_accuracy,
    keyword_hit_rate,
    precision_at_k,
    recall_at_k,
    reciprocal_rank,
)
from app.rag.chain import run_rag_chat

settings = get_settings()

REFUSAL_PHRASES = (
    "don't contain",
    "do not contain",
    "couldn't find",
    "could not find",
    "not available",
    "does not offer",
    "doesn't offer",
    "no cryptocurrency",
    "not mentioned",
    "not covered",
)

def _is_refusal(answer: str) -> bool:
    lower = answer.lower()
    return any(p in lower for p in REFUSAL_PHRASES)

async def run_evaluation() -> dict[str, Any]:
    questions_path = Path(settings.eval_questions_path)
    results_dir = Path(settings.eval_results_dir)
    results_dir.mkdir(parents=True, exist_ok=True)

    questions = json.loads(questions_path.read_text(encoding="utf-8"))
    seen_docs = set()
    sample_six = []
    for q in questions:
        doc = q["expected_docs"][0] if q.get("expected_docs") else None
        if doc and doc not in seen_docs:
            seen_docs.add(doc)
            sample_six.append(q)
    questions = sample_six
    details: list[dict[str, Any]] = []

    for q in questions:
        resp = await run_rag_chat(question=q["question"], conversation_id=f"eval-{q['id']}")
        sources = [s.model_dump() for s in resp.sources]
        retrieved_docs = [s["document"] for s in sources]
        expected_docs = q.get("expected_docs", [])
        expected_keywords = q.get("expected_keywords", [])
        answerable = q.get("answerable", True)

        row = {
            "id": q["id"],
            "category": q["category"],
            "question": q["question"],
            "answer": resp.answer,
            "answerable": answerable,
            "grounded": resp.grounded,
            "refused": _is_refusal(resp.answer),
            "confidence": resp.confidence,
            "latency_ms": resp.latency_ms,
            "sources": sources,
            "precision_at_4": round(precision_at_k(retrieved_docs, expected_docs, k=4), 4),
            "recall_at_4": round(recall_at_k(retrieved_docs, expected_docs, k=4), 4),
            "mrr": round(reciprocal_rank(retrieved_docs, expected_docs), 4),
            "keyword_score": round(keyword_hit_rate(resp.answer, expected_keywords), 4),
            "citation_accuracy": round(citation_accuracy(sources, expected_docs), 4),
        }
        details.append(row)
        print(f"[{q['id']}] {q['category']} | grounded={resp.grounded} | conf={resp.confidence} | {resp.latency_ms}ms")

    timestamp = datetime.now(timezone.utc).isoformat()
    summary = {
        "timestamp": timestamp,
        "metrics": aggregate_metrics(details),
        "details": details,
    }

    out_file = results_dir / f"eval_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.json"
    out_file.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nSaved evaluation report to {out_file}")
    print(json.dumps(summary["metrics"], indent=2))
    return summary

if __name__ == "__main__":
    asyncio.run(run_evaluation())