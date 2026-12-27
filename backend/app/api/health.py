from fastapi import APIRouter

from app.config import get_settings
from app.rag.vector_store import vector_store
from app.schemas import HealthResponse

router = APIRouter(tags=["Health"])
settings = get_settings()


@router.get("/", response_model=HealthResponse)
@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    return HealthResponse(
        status="ok",
        app=settings.app_name,
        version=settings.app_version,
        vector_store_chunks=vector_store.count(),
    )