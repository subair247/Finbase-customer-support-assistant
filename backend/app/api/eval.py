import json
from pathlib import Path

from fastapi import APIRouter

from app.config import get_settings
from app.schemas import EvalSummaryResponse

router = APIRouter(prefix="/api/eval", tags=["Evaluation"])
settings = get_settings()


@router.get("/results", response_model=EvalSummaryResponse)
async def get_latest_eval_results() -> EvalSummaryResponse:
    results_dir = Path(settings.eval_results_dir)
    if not results_dir.exists():
        return EvalSummaryResponse(available=False)

    json_files = sorted(results_dir.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not json_files:
        return EvalSummaryResponse(available=False)

    try:
        payload = json.loads(json_files[0].read_text(encoding="utf-8"))
        return EvalSummaryResponse(
            available=True,
            timestamp=payload.get("timestamp"),
            metrics=payload.get("metrics", {}),
            details=payload.get("details", []),
        )
    except Exception:
        return EvalSummaryResponse(available=False)