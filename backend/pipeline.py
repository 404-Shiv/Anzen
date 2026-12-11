"""
ANZEN Video Processing Pipeline
================================
Main orchestrator that ties together all components:
    Camera → YOLO Detector → Compliance Engine → Temporal Validator → Session Manager

Runs in a background thread so the FastAPI server stays responsive.
Provides annotated frames (with bounding boxes) for MJPEG video streaming.
"""

import cv2
import threading
import time
import logging
import numpy as np
from backend.camera.camera import CameraManager
from backend.detection.detector import PPEDetector
from backend.detection.compliance import ComplianceEngine
from backend.detection.session import InspectionSession
from backend.config import settings, runtime_config

logger = logging.getLogger(__name__)

# --- Bounding Box Colors (BGR format for OpenCV) ---
COLORS = {
    "helmet": (0, 200, 0),       # Green
    "vest": (200, 200, 0),       # Cyan
    "mask": (200, 100, 0),       # Blue
    "person": (150, 150, 150),   # Gray
}

# Status banner colors
STATUS_COLORS = {
    "COMPLIANT": (0, 180, 0),        # Green
    "NON_COMPLIANT": (0, 0, 220),    # Red
    "ANALYZING": (0, 180, 220),      # Yellow/Orange
    "WAITING": (150, 150, 150),      # Gray
    "MULTIPLE_PEOPLE": (0, 100, 220), # Orange
}


class Pipeline:
    """
    Main video processing pipeline.

    Orchestration flow (per frame):
    1. Grab frame from CameraManager
    2. Run YOLO detection to find PPE items and persons
    3. Evaluate single-frame compliance via ComplianceEngine
    4. Feed result into InspectionSession (which handles temporal validation)
    5. Draw bounding boxes and status overlay on the frame
    6. Store annotated frame for MJPEG streaming

    The pipeline runs in its own background thread.
    """

    def __init__(self):
        # Initialize components
        self.camera = CameraManager(source=settings.get_camera_source())

        self.detector = PPEDetector(
            model_path=str(settings.get_absolute_model_path()),
            confidence_threshold=runtime_config.confidence_threshold,
            class_name_map=settings.class_name_map,
        )

        self.compliance_engine = ComplianceEngine(
            required_ppe=runtime_config.required_ppe,
        )

        self.session = InspectionSession(
            temporal_window=runtime_config.temporal_window,
            temporal_threshold=runtime_config.temporal_threshold,
            required_ppe=runtime_config.required_ppe,
            snapshot_dir=str(settings.get_absolute_snapshot_dir()),
        )

        # Threading
        self._running = False
        self._thread: threading.Thread | None = None
        self._lock = threading.Lock()

        # Latest annotated frame for MJPEG streaming
        self._annotated_frame: np.ndarray | None = None

        # Current live status (read by the API)
        self._live_status: dict = {
            "status": "WAITING",
            "message": "Waiting for worker",
            "helmet": {"detected": False, "confidence": 0.0},
            "vest": {"detected": False, "confidence": 0.0},
            "mask": {"detected": False, "confidence": 0.0},
            "missing_ppe": [],
            "person_count": 0,
            "model_loaded": False,
            "camera_active": False,
            "session_active": False,
        }

    def start(self):
        """Start the camera and processing pipeline."""
        # Start camera
        camera_ok = self.camera.start()
        self._live_status["camera_active"] = camera_ok
        self._live_status["model_loaded"] = self.detector.model_loaded

        if not camera_ok:
            logger.warning("Camera not available — pipeline will show placeholder")

        if not self.detector.model_loaded:
            logger.warning(
                "PPE model not loaded — pipeline running without AI detection. "
                f"Add model to: {settings.get_absolute_model_path()}"
            )

        # Start processing thread
        self._running = True
        self._thread = threading.Thread(
            target=self._processing_loop,
            daemon=True,
            name="Pipeline",
        )
        self._thread.start()
        logger.info("Processing pipeline started")

    def _processing_loop(self):
        """
        Main processing loop running in a background thread.
        Continuously processes frames from the camera.
        """
        while self._running:
            try:
                # --- Step 1: Grab frame ---
                frame = self.camera.get_frame()

                if frame is None:
                    # No frame available — show placeholder
                    placeholder = self._create_placeholder("No camera feed")
                    with self._lock:
                        self._annotated_frame = placeholder
                    time.sleep(0.1)
                    continue

                # --- Step 2: Run YOLO detection ---
                detections = self.detector.detect(
                    frame,
                    confidence_threshold=runtime_config.confidence_threshold,
                )

                # --- Step 3: Evaluate single-frame compliance ---
                self.compliance_engine.required_ppe = runtime_config.required_ppe
                compliance_result = self.compliance_engine.evaluate(detections)

                # --- Step 4: Feed into session manager ---
                self.session.process_frame(compliance_result, frame)

                # --- Step 5: Get session status for live display ---
                session_status = self.session.get_status()

                # --- Step 6: Draw bounding boxes and overlays ---
                annotated = self._draw_annotations(
                    frame.copy(), detections, compliance_result, session_status
                )

                # --- Step 7: Update shared state ---
                with self._lock:
                    self._annotated_frame = annotated
                    self._update_live_status(compliance_result, session_status)

                # Small sleep to control frame rate (~15-20 FPS processing)
                time.sleep(0.03)

            except Exception as e:
                logger.error(f"Pipeline error: {e}", exc_info=True)
                time.sleep(0.5)

    def _draw_annotations(self, frame, detections, compliance, session_status) -> np.ndarray:
        """
        Draw bounding boxes, labels, and status overlay on the frame.

        For each detection:
        - Draw a colored bounding box around the object
        - Label with class name and confidence percentage

        At the top of the frame:
        - Draw a status banner showing the current compliance state
        """
        # --- Draw bounding boxes for each detection ---
        for det in detections:
            color = COLORS.get(det.class_name, (200, 200, 200))
            x1, y1, x2, y2 = det.bbox

            # Draw rectangle
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)

            # Draw label with confidence
            label = f"{det.class_name.upper()} {det.confidence:.0%}"
            label_size, _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)
            # Background for label text
            cv2.rectangle(
                frame,
                (x1, y1 - label_size[1] - 10),
                (x1 + label_size[0] + 6, y1),
                color,
                -1,
            )
            cv2.putText(
                frame, label,
                (x1 + 3, y1 - 5),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6,
                (255, 255, 255), 2,
            )

        # --- Draw status banner at the top ---
        status = session_status.get("status", "WAITING")
        message = session_status.get("message", "")
        banner_color = STATUS_COLORS.get(status, (150, 150, 150))

        h, w = frame.shape[:2]
        # Semi-transparent banner
        overlay = frame.copy()
        cv2.rectangle(overlay, (0, 0), (w, 50), banner_color, -1)
        cv2.addWeighted(overlay, 0.7, frame, 0.3, 0, frame)

        # Status text
        status_text = f"{status}"
        if message:
            status_text += f" | {message}"
        cv2.putText(
            frame, status_text,
            (10, 35),
            cv2.FONT_HERSHEY_SIMPLEX, 0.8,
            (255, 255, 255), 2,
        )

        # --- Draw PPE checklist in bottom-left ---
        if compliance.person_count == 1:
            y_offset = h - 100
            items = [
                ("HELMET", compliance.helmet_detected, compliance.helmet_confidence),
                ("VEST", compliance.vest_detected, compliance.vest_confidence),
                ("MASK", compliance.mask_detected, compliance.mask_confidence),
            ]
            for name, detected, conf in items:
                icon = "✓" if detected else "✗"
                color_text = (0, 220, 0) if detected else (0, 0, 220)
                text = f"{icon} {name}: {'OK' if detected else 'MISSING'}"
                if detected and conf > 0:
                    text += f" ({conf:.0%})"
                cv2.putText(
                    frame, text,
                    (10, y_offset),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55,
                    color_text, 2,
                )
                y_offset += 28

        return frame

    def _create_placeholder(self, message: str) -> np.ndarray:
        """Create a placeholder frame when camera is unavailable."""
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        frame[:] = (40, 40, 40)  # Dark gray background

        # Center text
        text_size, _ = cv2.getTextSize(message, cv2.FONT_HERSHEY_SIMPLEX, 1.0, 2)
        x = (640 - text_size[0]) // 2
        y = (480 + text_size[1]) // 2
        cv2.putText(
            frame, message, (x, y),
            cv2.FONT_HERSHEY_SIMPLEX, 1.0, (200, 200, 200), 2,
        )
        return frame

    def _update_live_status(self, compliance, session_status):
        """Update the live status dictionary that the API reads."""
        status = session_status.get("status", "WAITING")

        # Get temporal data if available
        temporal = session_status.get("temporal", {})

        self._live_status = {
            "status": status,
            "message": session_status.get("message", ""),
            "helmet": {
                "detected": temporal.get("helmet_detected", compliance.helmet_detected),
                "confidence": temporal.get("helmet_confidence", compliance.helmet_confidence),
            },
            "vest": {
                "detected": temporal.get("vest_detected", compliance.vest_detected),
                "confidence": temporal.get("vest_confidence", compliance.vest_confidence),
            },
            "mask": {
                "detected": temporal.get("mask_detected", compliance.mask_detected),
                "confidence": temporal.get("mask_confidence", compliance.mask_confidence),
            },
            "missing_ppe": temporal.get("missing_ppe", compliance.missing_ppe),
            "person_count": compliance.person_count,
            "model_loaded": self.detector.model_loaded,
            "camera_active": self.camera.is_active(),
            "session_active": self.session.state != "IDLE",
        }

    def get_annotated_frame(self) -> np.ndarray | None:
        """Get the latest annotated frame for MJPEG streaming."""
        with self._lock:
            if self._annotated_frame is None:
                return None
            return self._annotated_frame.copy()

    def get_live_status(self) -> dict:
        """Get the current live status for the API."""
        with self._lock:
            return dict(self._live_status)

    def update_config(self):
        """Apply updated runtime configuration to all components."""
        self.detector.confidence_threshold = runtime_config.confidence_threshold
        self.compliance_engine.required_ppe = runtime_config.required_ppe
        self.session.update_config(
            temporal_window=runtime_config.temporal_window,
            temporal_threshold=runtime_config.temporal_threshold,
            required_ppe=runtime_config.required_ppe,
        )

    def stop(self):
        """Stop the pipeline and release resources."""
        self._running = False
        if self._thread is not None:
            self._thread.join(timeout=3.0)
            self._thread = None
        self.camera.stop()
        logger.info("Processing pipeline stopped")


# Global pipeline instance (initialized in main.py)
pipeline: Pipeline | None = None
