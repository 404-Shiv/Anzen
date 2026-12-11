"""
ANZEN Configuration Module
==========================
Loads application settings from environment variables / .env file.
Uses Pydantic Settings for type-safe configuration with defaults.
"""

import os
import json
from pathlib import Path
from pydantic_settings import BaseSettings
from pydantic import Field


# Project root directory (one level up from backend/)
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Path to the runtime config file (user-adjustable settings persisted as JSON)
RUNTIME_CONFIG_PATH = PROJECT_ROOT / "data" / "config.json"


class Settings(BaseSettings):
    """
    Application settings loaded from .env file or environment variables.
    These are the INITIAL defaults; runtime-adjustable settings (confidence,
    temporal window, etc.) are loaded from data/config.json at startup.
    """

    # --- Model ---
    model_path: str = Field(
        default="models/best.pt",
        description="Path to the YOLO PPE model weights file"
    )

    # --- Camera ---
    camera_source: str = Field(
        default="0",
        description="Camera source: 0 for webcam, or RTSP URL"
    )

    # --- Detection ---
    confidence_threshold: float = Field(
        default=0.50,
        ge=0.0, le=1.0,
        description="Minimum confidence score for valid detections"
    )

    # --- Temporal Validation ---
    temporal_window: int = Field(
        default=5,
        ge=1, le=30,
        description="Number of frames in the rolling validation window"
    )
    temporal_threshold: float = Field(
        default=0.6,
        ge=0.0, le=1.0,
        description="Fraction of window frames required to confirm detection"
    )

    # --- Required PPE ---
    required_ppe: list[str] = Field(
        default=["helmet", "vest", "mask"],
        description="List of PPE items required for compliance"
    )

    # --- Class Name Mapping ---
    # Maps model output class names to standardized ANZEN PPE names.
    # Adjust this if your trained model uses different label names.
    class_name_map: dict[str, str] = Field(
        default={
            # Common PPE model label variants → standardized names
            "helmet": "helmet",
            "hardhat": "helmet",
            "hard-hat": "helmet",
            "safety_helmet": "helmet",
            "head": "helmet",
            "vest": "vest",
            "safety_vest": "vest",
            "safety-vest": "vest",
            "safety vest": "vest",
            "jacket": "vest",
            "mask": "mask",
            "face_mask": "mask",
            "face-mask": "mask",
            "facemask": "mask",
            "person": "person",
            "worker": "person",
        },
        description="Mapping from model class names to standardized ANZEN names"
    )

    # --- Database ---
    database_path: str = Field(
        default="data/anzen.db",
        description="Path to the SQLite database file"
    )

    # --- Snapshots ---
    snapshot_dir: str = Field(
        default="snapshots",
        description="Directory to save violation snapshot images"
    )

    # --- Server ---
    host: str = Field(default="0.0.0.0")
    port: int = Field(default=8000)

    model_config = {
        "env_file": str(PROJECT_ROOT / ".env"),
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }

    def get_absolute_model_path(self) -> Path:
        """Resolve model path relative to project root."""
        p = Path(self.model_path)
        if not p.is_absolute():
            p = PROJECT_ROOT / p
        return p

    def get_absolute_db_path(self) -> Path:
        """Resolve database path relative to project root."""
        p = Path(self.database_path)
        if not p.is_absolute():
            p = PROJECT_ROOT / p
        return p

    def get_absolute_snapshot_dir(self) -> Path:
        """Resolve snapshot directory relative to project root."""
        p = Path(self.snapshot_dir)
        if not p.is_absolute():
            p = PROJECT_ROOT / p
        return p

    def get_camera_source(self):
        """Return camera source as int (for webcam index) or str (for RTSP URL)."""
        try:
            return int(self.camera_source)
        except ValueError:
            return self.camera_source  # RTSP URL string


class RuntimeConfig:
    """
    Runtime-adjustable settings that can be changed via the Settings API.
    Persisted to data/config.json so they survive restarts.
    """

    def __init__(self, settings: Settings):
        self.confidence_threshold = settings.confidence_threshold
        self.temporal_window = settings.temporal_window
        self.temporal_threshold = settings.temporal_threshold
        self.required_ppe = list(settings.required_ppe)
        self._load()

    def _load(self):
        """Load persisted runtime config from JSON file if it exists."""
        if RUNTIME_CONFIG_PATH.exists():
            try:
                with open(RUNTIME_CONFIG_PATH, "r") as f:
                    data = json.load(f)
                self.confidence_threshold = data.get("confidence_threshold", self.confidence_threshold)
                self.temporal_window = data.get("temporal_window", self.temporal_window)
                self.temporal_threshold = data.get("temporal_threshold", self.temporal_threshold)
                self.required_ppe = data.get("required_ppe", self.required_ppe)
            except (json.JSONDecodeError, IOError):
                pass  # Use defaults if file is corrupted

    def save(self):
        """Persist current runtime config to JSON file."""
        RUNTIME_CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(RUNTIME_CONFIG_PATH, "w") as f:
            json.dump({
                "confidence_threshold": self.confidence_threshold,
                "temporal_window": self.temporal_window,
                "temporal_threshold": self.temporal_threshold,
                "required_ppe": self.required_ppe,
            }, f, indent=2)

    def to_dict(self) -> dict:
        """Return current config as a dictionary."""
        return {
            "confidence_threshold": self.confidence_threshold,
            "temporal_window": self.temporal_window,
            "temporal_threshold": self.temporal_threshold,
            "required_ppe": self.required_ppe,
        }


# Global singleton instances
settings = Settings()
runtime_config = RuntimeConfig(settings)
