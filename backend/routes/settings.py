"""
ANZEN Settings Route
====================
API endpoints for reading and updating system configuration.
Settings are persisted to data/config.json.
"""

from fastapi import APIRouter
from backend.schemas import ConfigResponse, ConfigUpdate
from backend.config import runtime_config
import backend.pipeline as pipeline_module

router = APIRouter(prefix="/api")


@router.get("/config", response_model=ConfigResponse)
async def get_config():
    """
    Get the current system configuration.
    """
    return ConfigResponse(**runtime_config.to_dict())


@router.put("/config", response_model=ConfigResponse)
async def update_config(update: ConfigUpdate):
    """
    Update system configuration.

    Accepts partial updates — only provided fields are changed.
    Changes are:
    1. Applied to the runtime config
    2. Persisted to data/config.json
    3. Propagated to the processing pipeline
    """
    # Apply updates to runtime config
    if update.confidence_threshold is not None:
        runtime_config.confidence_threshold = update.confidence_threshold

    if update.temporal_window is not None:
        runtime_config.temporal_window = update.temporal_window

    if update.temporal_threshold is not None:
        runtime_config.temporal_threshold = update.temporal_threshold

    if update.required_ppe is not None:
        # Validate PPE items
        valid_ppe = [p for p in update.required_ppe if p in ("helmet", "vest", "mask")]
        runtime_config.required_ppe = valid_ppe

    # Persist to disk
    runtime_config.save()

    # Propagate to the running pipeline
    pipe = pipeline_module.pipeline
    if pipe is not None:
        pipe.update_config()

    return ConfigResponse(**runtime_config.to_dict())
