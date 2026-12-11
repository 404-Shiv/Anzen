"""
ANZEN Compliance Engine Tests
=============================
Tests all PPE compliance logic combinations.
"""

import pytest
from backend.detection.compliance import ComplianceEngine, ComplianceResult
from backend.detection.detector import Detection


def make_detections(
    person: bool = True,
    helmet: bool = False,
    vest: bool = False,
    mask: bool = False,
    person_count: int = 1,
    helmet_conf: float = 0.90,
    vest_conf: float = 0.90,
    mask_conf: float = 0.90,
) -> list[Detection]:
    """Helper to create a list of Detection objects for testing."""
    detections = []

    for _ in range(person_count if person else 0):
        detections.append(Detection("person", 0.95, [100, 50, 400, 500]))

    if helmet:
        detections.append(Detection("helmet", helmet_conf, [150, 30, 350, 120]))
    if vest:
        detections.append(Detection("vest", vest_conf, [120, 150, 380, 400]))
    if mask:
        detections.append(Detection("mask", mask_conf, [180, 50, 320, 130]))

    return detections


class TestComplianceEngine:
    """Tests for the PPE compliance evaluation engine."""

    def setup_method(self):
        """Create a fresh engine for each test."""
        self.engine = ComplianceEngine(required_ppe=["helmet", "vest", "mask"])

    # --- Full compliance ---

    def test_all_ppe_detected_is_compliant(self):
        """When all 3 PPE items are detected → COMPLIANT."""
        detections = make_detections(helmet=True, vest=True, mask=True)
        result = self.engine.evaluate(detections)

        assert result.status == "COMPLIANT"
        assert result.helmet_detected is True
        assert result.vest_detected is True
        assert result.mask_detected is True
        assert result.missing_ppe == []

    # --- Single missing items ---

    def test_missing_mask_is_non_compliant(self):
        """Helmet + Vest detected, Mask missing → NON_COMPLIANT."""
        detections = make_detections(helmet=True, vest=True, mask=False)
        result = self.engine.evaluate(detections)

        assert result.status == "NON_COMPLIANT"
        assert result.mask_detected is False
        assert result.missing_ppe == ["mask"]

    def test_missing_helmet_is_non_compliant(self):
        """Vest + Mask detected, Helmet missing → NON_COMPLIANT."""
        detections = make_detections(helmet=False, vest=True, mask=True)
        result = self.engine.evaluate(detections)

        assert result.status == "NON_COMPLIANT"
        assert result.helmet_detected is False
        assert result.missing_ppe == ["helmet"]

    def test_missing_vest_is_non_compliant(self):
        """Helmet + Mask detected, Vest missing → NON_COMPLIANT."""
        detections = make_detections(helmet=True, vest=False, mask=True)
        result = self.engine.evaluate(detections)

        assert result.status == "NON_COMPLIANT"
        assert result.vest_detected is False
        assert result.missing_ppe == ["vest"]

    # --- Multiple missing items ---

    def test_missing_helmet_and_vest(self):
        """Only Mask detected → NON_COMPLIANT, missing helmet + vest."""
        detections = make_detections(helmet=False, vest=False, mask=True)
        result = self.engine.evaluate(detections)

        assert result.status == "NON_COMPLIANT"
        assert set(result.missing_ppe) == {"helmet", "vest"}

    def test_all_ppe_missing(self):
        """Person detected but no PPE → NON_COMPLIANT, all missing."""
        detections = make_detections(helmet=False, vest=False, mask=False)
        result = self.engine.evaluate(detections)

        assert result.status == "NON_COMPLIANT"
        assert set(result.missing_ppe) == {"helmet", "vest", "mask"}

    # --- Person detection ---

    def test_no_person_is_waiting(self):
        """No person detected → WAITING status."""
        detections = make_detections(person=False)
        result = self.engine.evaluate(detections)

        assert result.status == "WAITING"
        assert result.person_count == 0

    def test_multiple_persons_rejected(self):
        """Multiple persons detected → MULTIPLE_PEOPLE status."""
        detections = make_detections(person=True, person_count=3)
        result = self.engine.evaluate(detections)

        assert result.status == "MULTIPLE_PEOPLE"
        assert result.person_count == 3

    def test_empty_detections_is_waiting(self):
        """Empty detection list → WAITING (no person)."""
        result = self.engine.evaluate([])

        assert result.status == "WAITING"
        assert result.person_count == 0

    # --- Confidence scores ---

    def test_confidence_scores_captured(self):
        """Confidence scores are correctly recorded."""
        detections = make_detections(
            helmet=True, vest=True, mask=True,
            helmet_conf=0.94, vest_conf=0.91, mask_conf=0.88,
        )
        result = self.engine.evaluate(detections)

        assert result.helmet_confidence == pytest.approx(0.94)
        assert result.vest_confidence == pytest.approx(0.91)
        assert result.mask_confidence == pytest.approx(0.88)

    # --- Custom required PPE ---

    def test_custom_required_ppe(self):
        """Engine with only helmet required → vest/mask not checked."""
        engine = ComplianceEngine(required_ppe=["helmet"])
        detections = make_detections(helmet=True, vest=False, mask=False)
        result = engine.evaluate(detections)

        assert result.status == "COMPLIANT"
        assert result.missing_ppe == []

    def test_custom_required_ppe_missing(self):
        """Engine with only helmet required, helmet missing → NON_COMPLIANT."""
        engine = ComplianceEngine(required_ppe=["helmet"])
        detections = make_detections(helmet=False, vest=True, mask=True)
        result = engine.evaluate(detections)

        assert result.status == "NON_COMPLIANT"
        assert result.missing_ppe == ["helmet"]

    # --- Highest confidence selection ---

    def test_highest_confidence_selected(self):
        """When multiple detections of same class, highest confidence wins."""
        detections = [
            Detection("person", 0.95, [100, 50, 400, 500]),
            Detection("helmet", 0.70, [150, 30, 350, 120]),
            Detection("helmet", 0.94, [160, 35, 340, 115]),  # Higher confidence
            Detection("vest", 0.91, [120, 150, 380, 400]),
            Detection("mask", 0.88, [180, 50, 320, 130]),
        ]
        result = self.engine.evaluate(detections)

        assert result.status == "COMPLIANT"
        assert result.helmet_confidence == pytest.approx(0.94)
