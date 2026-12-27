import math
from threading import Lock
from typing import Any

from sentence_transformers import CrossEncoder

from app.config import get_settings

settings = get_settings()

class RerankerService:
    """Reranks hybrid candidates with a lightweight CrossEncoder model."""

    def __init__(self, model_name: str | None = None) -> None:
        self.model_name = model_name or settings.reranker_model
        self._model: CrossEncoder | None = None
        self._lock = Lock()

    def _get_model(self):
        if not settings.enable_reranker:
            return None
        if self._model is None:
            with self._lock:
                if self._model is None:
                    try:
                        from sentence_transformers import CrossEncoder
                        self._model = CrossEncoder(self.model_name)
                    except Exception:
                        return None
        return self._model

    @staticmethod
    def _sigmoid(x: float) -> float:
        return 1.0 / (1.0 + math.exp(-max(-10.0, min(10.0, x))))

    def rerank(self, query: str, candidates: list[dict[str, Any]], top_k: int | None = None) -> list[dict[str, Any]]:
        limit = top_k or settings.top_k
        if not candidates:
            return []

        model = self._get_model()
        if model is None:
            return candidates[:limit]

        pairs = [(query, c["text"]) for c in candidates]
        raw_scores = model.predict(pairs)

        reranked: list[dict[str, Any]] = []
        for item, raw_score in zip(candidates, raw_scores):
            ce_prob = self._sigmoid(float(raw_score))
            
            blended = round(0.6 * ce_prob + 0.4 * float(item.get("score", 0.0)), 4)
            reranked.append(
                {
                    **item,
                    "rerank_score": round(ce_prob, 4),
                    "score": blended,
                }
            )

        reranked.sort(key=lambda x: x["score"], reverse=True)
        return reranked[:limit]

reranker_service = RerankerService()