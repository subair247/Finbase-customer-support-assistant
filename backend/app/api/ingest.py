from fastapi import APIRouter, BackgroundTasks, Query

from app.ingestion.pipeline import run_ingestion_pipeline
from app.schemas import IngestResponse
from app.system.cache import response_cache
from app.system.logger import configure_logging, log_event

router = APIRouter(prefix="/api", tags=["Ingestion"])
logger = configure_logging()


def _run_ingestion_job(force: bool) -> None:
    result = run_ingestion_pipeline(force=force)
    if result.get("files_processed", 0) > 0:
        response_cache.clear()
    log_event(logger, "background_ingestion_finished", **result)


@router.post("/ingest", response_model=IngestResponse)
async def ingest_endpoint(
    background_tasks: BackgroundTasks,
    force: bool = Query(default=False, description="Re-index all documents even if unchanged."),
) -> IngestResponse:
    background_tasks.add_task(_run_ingestion_job, force)
    return IngestResponse(
        status="accepted",
        message="Ingestion started in the background. Check logs or /health for updated chunk count.",
    )