"""
ANZEN Compliance Engine
=======================
Evaluates PPE compliance for a single frame's detections.

Key concepts:
- Takes a list of Detection objects from the YOLO detector
- Checks the single-person checkpoint constraint
- Determines which required PPE items are detected vs missing
- Returns a structured ComplianceResult

Compliance logic:
    If ALL required PPE items are detected → COMPLIANT
    If ANY required PPE item is missing   → NON_COMPLIANT
"""

import logging
from backend.detection.detector import Detection

logger = logging.getLogger(__name__)


class ComplianceResult:
    """
    Result of a PPE compliance evaluation for a single frame.

    Attributes:
        status: One of WAITING, MULTIPLE_PEOPLE, ANALYZING, COMPLIANT, NON_COMPLIANT
        helmet_detected: Whether a helmet was detected
        vest_detected: Whether a safety vest was detected
        mask_detected: Whether a face mask was detected
        helmet_confidence: Confidence score for helmet detection
        vest_confidence: Confidence score for vest detection
        mask_confidence: Confidence score for mask detection
        missing_ppe: List of missing PPE item names
        person_count: Number of persons detected in the frame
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
        }


class ComplianceEngine:
    """
    Evaluates PPE compliance from detection results.

    This engine processes the raw detections from the YOLO model and
    determines:
    1. How many persons are in the frame (single-person checkpoint)
    2. Which PPE items are detected on the worker
    3. Whether the worker is COMPLIANT or NON_COMPLIANT

    Usage:
        engine = ComplianceEngine(required_ppe=["helmet", "vest", "mask"])
        result = engine.evaluate(detections)
    """

    def __init__(self, required_ppe: list[str] | None = None):
        """
        Args:
            required_ppe: List of PPE items required for compliance.
                          Defaults to ["helmet", "vest", "mask"].
        """
        self.required_ppe = required_ppe or ["helmet", "vest", "mask"]

    def evaluate(self, detections: list[Detection]) -> ComplianceResult:
        """
        Evaluate PPE compliance from a list of detections.

        Logic flow:
        1. Count persons detected
        2. If no person → WAITING (no one in inspection area)
        3. If multiple persons → MULTIPLE_PEOPLE (only one allowed)
        4. If exactly one person → check each required PPE item
        5. Determine COMPLIANT or NON_COMPLIANT

        Args:
            detections: List of Detection objects from the YOLO detector

        Returns:
            ComplianceResult with status and per-item details
        """
        result = ComplianceResult()

        # --- Step 1: Count persons ---
        persons = [d for d in detections if d.class_name == "person"]
        result.person_count = len(persons)

        # --- Step 2: No person detected ---
        if result.person_count == 0:
            result.status = "WAITING"
            result.missing_ppe = []
            return result

        # --- Step 3: Multiple persons detected ---
        if result.person_count > 1:
            result.status = "MULTIPLE_PEOPLE"
            result.missing_ppe = []
            return result

        # --- Step 4: Exactly one person — evaluate PPE ---
        # Find the highest-confidence detection for each PPE class
        ppe_detections: dict[str, Detection] = {}
        for det in detections:
            if det.class_name in ("helmet", "vest", "mask"):
                # Keep the highest confidence detection for each PPE type
                if det.class_name not in ppe_detections or \
                   det.confidence > ppe_detections[det.class_name].confidence:
                    ppe_detections[det.class_name] = det

        # Check each required PPE item
        if "helmet" in self.required_ppe:
            if "helmet" in ppe_detections:
                result.helmet_detected = True
                result.helmet_confidence = ppe_detections["helmet"].confidence
            else:
                result.helmet_detected = False

        if "vest" in self.required_ppe:
            if "vest" in ppe_detections:
                result.vest_detected = True
                result.vest_confidence = ppe_detections["vest"].confidence
            else:
                result.vest_detected = False

        if "mask" in self.required_ppe:
            if "mask" in ppe_detections:
                result.mask_detected = True
                result.mask_confidence = ppe_detections["mask"].confidence
            else:
                result.mask_detected = False

        # --- Step 5: Determine compliance ---
        missing = []
        if "helmet" in self.required_ppe and not result.helmet_detected:
            missing.append("helmet")
        if "vest" in self.required_ppe and not result.vest_detected:
            missing.append("vest")
        if "mask" in self.required_ppe and not result.mask_detected:
            missing.append("mask")

        result.missing_ppe = missing

        if len(missing) == 0:
            result.status = "COMPLIANT"
        else:
            result.status = "NON_COMPLIANT"

        return result
