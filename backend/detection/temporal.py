"""
ANZEN Temporal Validator
========================
Reduces false alerts by requiring PPE detection consistency across multiple frames.

Key concepts:
- Maintains a rolling window of recent compliance results
- A PPE item is confirmed detected only if it appears in a majority of recent frames
- A violation is confirmed only if the missing condition persists across the window
- Window size and threshold are configurable

Example with window=5, threshold=0.6 (need 3/5 frames):
    Frame 1: mask=missing
    Frame 2: mask=missing
    Frame 3: mask=detected  (momentary detection)
    Frame 4: mask=missing
    Frame 5: mask=missing

    → Mask detected in 1/5 frames (20%) < 60% threshold
    → Temporal result: mask=MISSING → Confirmed violation

This prevents flickering detections from causing false alerts.
"""

import logging
from collections import deque
from backend.detection.compliance import ComplianceResult

logger = logging.getLogger(__name__)


class TemporalResult:
    """
    Temporally validated compliance result.
    Same structure as ComplianceResult but with smoothed values.
    """

    def __init__(self):
        self.status: str = "WAITING"
        self.helmet_detected: bool = False
        self.vest_detected: bool = False
        self.mask_detected: bool = False
        self.helmet_confidence: float = 0.0
        self.vest_confidence: float = 0.0
        self.mask_confidence: float = 0.0
        self.missing_ppe: list[str] = []
        self.person_count: int = 0
        self.frames_analyzed: int = 0
        self.is_stable: bool = False  # True when window is full

    def to_dict(self) -> dict:
        return {
            "status": self.status,
            "helmet_detected": self.helmet_detected,
            "vest_detected": self.vest_detected,
            "mask_detected": self.mask_detected,
            "helmet_confidence": round(self.helmet_confidence, 4),
            "vest_confidence": round(self.vest_confidence, 4),
            "mask_confidence": round(self.mask_confidence, 4),
            "missing_ppe": self.missing_ppe,
            "person_count": self.person_count,
            "frames_analyzed": self.frames_analyzed,
            "is_stable": self.is_stable,
        }


class TemporalValidator:
    """
    Validates PPE compliance across multiple consecutive frames.

    Maintains a rolling window (deque) of ComplianceResult objects.
    For each PPE item, calculates the detection rate across the window.
    An item is confirmed detected only if its rate >= threshold.

    Usage:
        validator = TemporalValidator(window_size=5, threshold=0.6)
        validator.add_result(compliance_result)
        temporal_result = validator.get_result(required_ppe=["helmet", "vest", "mask"])
    """

    def __init__(self, window_size: int = 5, threshold: float = 0.6):
        """
        Args:
            window_size: Number of recent frames to consider
            threshold: Fraction of frames required to confirm a detection (0.0-1.0)
        """
        self.window_size = window_size
        self.threshold = threshold
        # Rolling window of recent compliance results
        self._window: deque[ComplianceResult] = deque(maxlen=window_size)

    def add_result(self, result: ComplianceResult):
        """Add a single-frame compliance result to the rolling window."""
        self._window.append(result)

    def get_result(self, required_ppe: list[str] | None = None) -> TemporalResult:
        """
        Calculate the temporally validated result from the rolling window.

        For each PPE item, counts how many frames in the window had it detected.
        If the detection rate >= threshold, the item is confirmed present.

        Returns:
            TemporalResult with smoothed detection states
        """
        required = required_ppe or ["helmet", "vest", "mask"]
        result = TemporalResult()
        result.frames_analyzed = len(self._window)

        if len(self._window) == 0:
            result.status = "WAITING"
            return result

        # Check if the window is full (enough frames for stable decision)
        result.is_stable = len(self._window) >= self.window_size

        # --- Check person presence across frames ---
        person_counts = [r.person_count for r in self._window]
        avg_persons = sum(person_counts) / len(person_counts)
        result.person_count = round(avg_persons)

        # If most recent frames have no person, status is WAITING
        recent_no_person = sum(1 for r in self._window if r.person_count == 0)
        if recent_no_person > len(self._window) * 0.5:
            result.status = "WAITING"
            return result

        # If most recent frames have multiple people
        recent_multi = sum(1 for r in self._window if r.person_count > 1)
        if recent_multi > len(self._window) * 0.5:
            result.status = "MULTIPLE_PEOPLE"
            return result

        # --- Calculate detection rates for each PPE item ---
        n = len(self._window)

        # Helmet: count frames where helmet was detected
        helmet_count = sum(1 for r in self._window if r.helmet_detected)
        helmet_rate = helmet_count / n
        result.helmet_detected = helmet_rate >= self.threshold if "helmet" in required else True

        # Average confidence across frames where detected
        helmet_confs = [r.helmet_confidence for r in self._window if r.helmet_detected]
        result.helmet_confidence = sum(helmet_confs) / len(helmet_confs) if helmet_confs else 0.0

        # Vest
        vest_count = sum(1 for r in self._window if r.vest_detected)
        vest_rate = vest_count / n
        result.vest_detected = vest_rate >= self.threshold if "vest" in required else True

        vest_confs = [r.vest_confidence for r in self._window if r.vest_detected]
        result.vest_confidence = sum(vest_confs) / len(vest_confs) if vest_confs else 0.0

        # Mask
        mask_count = sum(1 for r in self._window if r.mask_detected)
        mask_rate = mask_count / n
        result.mask_detected = mask_rate >= self.threshold if "mask" in required else True

        mask_confs = [r.mask_confidence for r in self._window if r.mask_detected]
        result.mask_confidence = sum(mask_confs) / len(mask_confs) if mask_confs else 0.0

        # --- Determine final compliance status ---
        missing = []
        if "helmet" in required and not result.helmet_detected:
            missing.append("helmet")
        if "vest" in required and not result.vest_detected:
            missing.append("vest")
        if "mask" in required and not result.mask_detected:
            missing.append("mask")

        result.missing_ppe = missing

        if len(missing) == 0:
            result.status = "COMPLIANT"
        else:
            result.status = "NON_COMPLIANT"

        return result

    def clear(self):
        """Clear the rolling window (e.g., when session resets)."""
        self._window.clear()

    @property
    def is_full(self) -> bool:
        """Check if the window has enough frames for a stable decision."""
        return len(self._window) >= self.window_size
