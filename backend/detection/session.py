"""
ANZEN Inspection Session Manager
=================================
Manages the lifecycle of a single PPE inspection session.

Key concepts:
- State machine: IDLE → ANALYZING → DECIDED → IDLE
- When exactly one person enters the camera view → start a new session
- Collect detections over multiple frames using temporal validation
- When the temporal validator reaches a stable decision → finalize
- Create ONE database record per inspection (not per frame)
- When the person leaves → reset for the next worker

This prevents flooding the database with per-frame records and ensures
each worker visit produces exactly one inspection result.
"""

import logging
import time
import asyncio
import cv2
from pathlib import Path
from backend.detection.temporal import TemporalValidator, TemporalResult
from backend.detection.compliance import ComplianceResult
from backend import database

logger = logging.getLogger(__name__)


class InspectionSession:
    """
    Manages a single inspection session for one worker.

    State machine:
        IDLE       → No one in the inspection area, waiting
        ANALYZING  → Person detected, collecting frames for temporal validation
        DECIDED    → Final compliance decision made, inspection logged
                     Stays in DECIDED until the person leaves

    Usage:
        session = InspectionSession(snapshot_dir="snapshots/")
        # In the processing loop:
        session.process_frame(compliance_result, frame)
        status = session.get_status()
    """

    # Session states
    IDLE = "IDLE"
    ANALYZING = "ANALYZING"
    DECIDED = "DECIDED"

    def __init__(
        self,
        temporal_window: int = 5,
        temporal_threshold: float = 0.6,
        required_ppe: list[str] | None = None,
        snapshot_dir: str = "snapshots",
    ):
        self.required_ppe = required_ppe or ["helmet", "vest", "mask"]
        self.snapshot_dir = Path(snapshot_dir)
        self.snapshot_dir.mkdir(parents=True, exist_ok=True)

        # Temporal validator for smoothing detections
        self._validator = TemporalValidator(
            window_size=temporal_window,
            threshold=temporal_threshold,
        )

        # Session state
        self._state: str = self.IDLE
        self._start_time: float = 0.0
        self._decision: TemporalResult | None = None
        self._last_inspection_id: int | None = None
        self._current_frame = None  # Latest frame for snapshot

        # Cooldown: minimum time between sessions (seconds)
        self._cooldown = 2.0
        self._last_decided_time: float = 0.0

    @property
    def state(self) -> str:
        return self._state

    @property
    def decision(self) -> TemporalResult | None:
        return self._decision

    @property
    def last_inspection_id(self) -> int | None:
        return self._last_inspection_id

    def process_frame(self, compliance_result: ComplianceResult, frame=None):
        """
        Process a single frame's compliance result.

        State transitions:
        - IDLE + person detected → ANALYZING
        - ANALYZING + temporal stable → DECIDED (log to DB)
        - DECIDED + person leaves → IDLE (reset)
        - ANALYZING + person leaves → IDLE (abort)

        Args:
            compliance_result: Single-frame compliance evaluation
            frame: The raw video frame (for saving violation snapshots)
        """
        self._current_frame = frame

        if self._state == self.IDLE:
            self._handle_idle(compliance_result)

        elif self._state == self.ANALYZING:
            self._handle_analyzing(compliance_result)

        elif self._state == self.DECIDED:
            self._handle_decided(compliance_result)

    def _handle_idle(self, result: ComplianceResult):
        """
        IDLE state: waiting for a single person to enter.
        Transition to ANALYZING when exactly one person is detected.
        """
        if result.person_count == 1:
            # Check cooldown to avoid rapid re-triggering
            if time.time() - self._last_decided_time < self._cooldown:
                return

            logger.info("Person detected — starting inspection session")
            self._state = self.ANALYZING
            self._start_time = time.time()
            self._decision = None
            self._last_inspection_id = None
            self._validator.clear()
            self._validator.add_result(result)

    def _handle_analyzing(self, result: ComplianceResult):
        """
        ANALYZING state: collecting frames for temporal validation.
        When the temporal window is full and stable → make final decision.
        """
        # Person left during analysis → abort
        if result.person_count == 0:
            logger.info("Person left during analysis — resetting session")
            self._reset()
            return

        # Multiple people → abort
        if result.person_count > 1:
            logger.info("Multiple people detected — resetting session")
            self._reset()
            return

        # Add frame result to temporal window
        self._validator.add_result(result)

        # Check if temporal validator has a stable decision
        temporal_result = self._validator.get_result(self.required_ppe)

        if temporal_result.is_stable:
            # Final decision reached
            self._decision = temporal_result
            self._state = self.DECIDED
            self._last_decided_time = time.time()

            logger.info(
                f"Inspection complete: {temporal_result.status} "
                f"(missing: {temporal_result.missing_ppe})"
            )

            # Log to database (async, fire-and-forget via event loop)
            self._log_inspection(temporal_result)

    def _handle_decided(self, result: ComplianceResult):
        """
        DECIDED state: waiting for the person to leave.
        Once they leave, reset for the next worker.
        """
        if result.person_count == 0:
            logger.info("Worker left inspection area — ready for next worker")
            self._reset()

    def _log_inspection(self, temporal_result: TemporalResult):
        """
        Save the inspection result to the database.
        Saves a violation snapshot if non-compliant.
        """
        # Save snapshot for violations
        snapshot_path = None
        if temporal_result.status == "NON_COMPLIANT" and self._current_frame is not None:
            try:
                filename = f"violation_{int(time.time())}.jpg"
                snapshot_path = str(self.snapshot_dir / filename)
                cv2.imwrite(snapshot_path, self._current_frame)
                logger.info(f"Violation snapshot saved: {snapshot_path}")
            except Exception as e:
                logger.error(f"Failed to save snapshot: {e}")
                snapshot_path = None

        # Insert into database using asyncio (we're called from a sync thread)
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                # Schedule the coroutine on the running event loop
                future = asyncio.run_coroutine_threadsafe(
                    database.insert_inspection(
                        status=temporal_result.status,
                        helmet_detected=temporal_result.helmet_detected,
                        vest_detected=temporal_result.vest_detected,
                        mask_detected=temporal_result.mask_detected,
                        missing_ppe=temporal_result.missing_ppe,
                        helmet_confidence=temporal_result.helmet_confidence,
                        vest_confidence=temporal_result.vest_confidence,
                        mask_confidence=temporal_result.mask_confidence,
                        snapshot_path=snapshot_path,
                    ),
                    loop,
                )
                # Store the inspection ID when available
                future.add_done_callback(self._on_inspection_saved)
            else:
                asyncio.run(
                    database.insert_inspection(
                        status=temporal_result.status,
                        helmet_detected=temporal_result.helmet_detected,
                        vest_detected=temporal_result.vest_detected,
                        mask_detected=temporal_result.mask_detected,
                        missing_ppe=temporal_result.missing_ppe,
                        helmet_confidence=temporal_result.helmet_confidence,
                        vest_confidence=temporal_result.vest_confidence,
                        mask_confidence=temporal_result.mask_confidence,
                        snapshot_path=snapshot_path,
                    )
                )
        except Exception as e:
            logger.error(f"Failed to log inspection: {e}")

    def _on_inspection_saved(self, future):
        """Callback when the inspection DB insert completes."""
        try:
            self._last_inspection_id = future.result()
            logger.info(f"Inspection logged with ID: {self._last_inspection_id}")
        except Exception as e:
            logger.error(f"Error saving inspection: {e}")

    def _reset(self):
        """Reset the session state for the next worker."""
        self._state = self.IDLE
        self._decision = None
        self._validator.clear()
        self._current_frame = None

    def get_status(self) -> dict:
        """Get the current session status for the API."""
        if self._state == self.IDLE:
            return {
                "session_state": self.IDLE,
                "status": "WAITING",
                "message": "Waiting for worker",
            }

        if self._state == self.ANALYZING:
            temporal = self._validator.get_result(self.required_ppe)
            return {
                "session_state": self.ANALYZING,
                "status": "ANALYZING",
                "message": "Analyzing PPE compliance...",
                "temporal": temporal.to_dict(),
            }

        if self._state == self.DECIDED and self._decision:
            entry = "ENTRY ALLOWED" if self._decision.status == "COMPLIANT" else "ENTRY DENIED"
            return {
                "session_state": self.DECIDED,
                "status": self._decision.status,
                "message": entry,
                "temporal": self._decision.to_dict(),
                "inspection_id": self._last_inspection_id,
            }

        return {"session_state": self._state, "status": "UNKNOWN"}

    def update_config(
        self,
        temporal_window: int | None = None,
        temporal_threshold: float | None = None,
        required_ppe: list[str] | None = None,
    ):
        """Update session configuration (from Settings API)."""
        if temporal_window is not None or temporal_threshold is not None:
            window = temporal_window or self._validator.window_size
            threshold = temporal_threshold or self._validator.threshold
            self._validator = TemporalValidator(
                window_size=window,
                threshold=threshold,
            )
        if required_ppe is not None:
            self.required_ppe = required_ppe
