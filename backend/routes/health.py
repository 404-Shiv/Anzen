"""
ANZEN Health Check Route
========================
Provides system health information.
"""

from fastapi import APIRouter
from backend.schemas import HealthResponse
from backend.config import settings
import backend.pipeline as pipeline_module

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """
    Health check endpoint.
    Returns model status, camera status, and configuration info.
    """
    pipe = pipeline_module.pipeline

    return HealthResponse(
        status="ok",
        model_loaded=pipe.detector.model_loaded if pipe else False,
        model_path=str(settings.get_absolute_model_path()),
        camera_active=pipe.camera.is_active() if pipe else False,
        camera_source=str(settings.camera_source),
    )
