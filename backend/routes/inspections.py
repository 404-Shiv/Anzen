"""
ANZEN Inspection Routes
=======================
API endpoints for live status, inspection records, and violations.
"""

from fastapi import APIRouter, Query
from backend import database
import backend.pipeline as pipeline_module

router = APIRouter(prefix="/api")


@router.get("/status")
async def get_live_status():
    """
    Get the current live status of the PPE monitoring system.
    Polled frequently by the frontend dashboard.

    Returns current detection state, compliance status,
    and per-PPE-item detection details.
    """
    pipe = pipeline_module.pipeline
    if pipe is None:
        return {
            "status": "OFFLINE",
            "message": "System not started",
            "helmet": {"detected": False, "confidence": 0.0},
            "vest": {"detected": False, "confidence": 0.0},
            "mask": {"detected": False, "confidence": 0.0},
            "missing_ppe": [],
            "person_count": 0,
            "model_loaded": False,
            "camera_active": False,
            "session_active": False,
        }

    return pipe.get_live_status()


@router.get("/inspections")
async def get_inspections(
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
):
    """
    Get paginated list of all inspection records.
    Most recent inspections first.
    """
    inspections = await database.get_inspections(limit=limit, offset=offset)
    return {"inspections": inspections, "count": len(inspections)}


@router.get("/violations")
async def get_violations(
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    ppe_filter: str | None = Query(default=None, description="Filter by: helmet, vest, mask"),
):
    """
    Get non-compliant inspections (violations).
    Optionally filter by specific missing PPE type.
    """
    violations = await database.get_violations(
        limit=limit, offset=offset, ppe_filter=ppe_filter
    )
    return {"violations": violations, "count": len(violations)}
