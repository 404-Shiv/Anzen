"""
ANZEN Pydantic Schemas
======================
Request/response models for the FastAPI API.
"""

from pydantic import BaseModel, Field
from typing import Optional


# --- Detection ---

class Detection(BaseModel):
    """A single object detection from the YOLO model."""
    class_name: str = Field(description="Standardized class name (helmet, vest, mask, person)")
    confidence: float = Field(description="Detection confidence score (0.0 - 1.0)")
    bbox: list[int] = Field(description="Bounding box [x1, y1, x2, y2]")


# --- Compliance ---

class PPEItemStatus(BaseModel):
    """Status of a single PPE item."""
    detected: bool
    confidence: float = 0.0


class ComplianceResult(BaseModel):
    """Result of PPE compliance evaluation for one frame."""
    status: str = Field(description="WAITING | MULTIPLE_PEOPLE | ANALYZING | COMPLIANT | NON_COMPLIANT")
    helmet: PPEItemStatus = PPEItemStatus(detected=False)
    vest: PPEItemStatus = PPEItemStatus(detected=False)
    mask: PPEItemStatus = PPEItemStatus(detected=False)
    missing_ppe: list[str] = []
    person_count: int = 0


# --- Live Status ---

class LiveStatus(BaseModel):
    """Current live status returned by GET /api/status."""
    status: str = "WAITING"
    message: str = "Waiting for worker"
    helmet: PPEItemStatus = PPEItemStatus(detected=False)
    vest: PPEItemStatus = PPEItemStatus(detected=False)
    mask: PPEItemStatus = PPEItemStatus(detected=False)
    missing_ppe: list[str] = []
    person_count: int = 0
    model_loaded: bool = False
    camera_active: bool = False
    session_active: bool = False


# --- Inspection ---

class InspectionRecord(BaseModel):
    """A completed inspection record from the database."""
    id: int
    timestamp: str
    status: str
    helmet_detected: bool
    vest_detected: bool
    mask_detected: bool
    missing_ppe: list[str]
    helmet_confidence: float
    vest_confidence: float
    mask_confidence: float
    snapshot_path: Optional[str] = None


# --- Analytics ---

class AnalyticsResponse(BaseModel):
    """Analytics data returned by GET /api/analytics."""
    total_inspections: int = 0
    compliant: int = 0
    non_compliant: int = 0
    compliance_rate: float = 0.0
    helmet_violations: int = 0
    vest_violations: int = 0
    mask_violations: int = 0
    recent_trend: list[dict] = []


# --- Config ---

class ConfigResponse(BaseModel):
    """Current configuration returned by GET /api/config."""
    confidence_threshold: float
    temporal_window: int
    temporal_threshold: float
    required_ppe: list[str]


class ConfigUpdate(BaseModel):
    """Configuration update payload for PUT /api/config."""
    confidence_threshold: Optional[float] = Field(None, ge=0.05, le=1.0)
    temporal_window: Optional[int] = Field(None, ge=1, le=30)
    temporal_threshold: Optional[float] = Field(None, ge=0.0, le=1.0)
    required_ppe: Optional[list[str]] = None


# --- Health ---

class HealthResponse(BaseModel):
    """Health check response."""
    status: str = "ok"
    model_loaded: bool = False
    model_path: str = ""
    camera_active: bool = False
    camera_source: str = ""
