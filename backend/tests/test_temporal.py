"""
ANZEN Temporal Validator Tests
==============================
Tests the rolling window temporal validation logic.
"""

import pytest
from backend.detection.temporal import TemporalValidator
from backend.detection.compliance import ComplianceResult


def make_compliance_result(
    helmet: bool = False,
    vest: bool = False,
    mask: bool = False,
    person_count: int = 1,
    helmet_conf: float = 0.9,
    vest_conf: float = 0.9,
    mask_conf: float = 0.9,
) -> ComplianceResult:
    """Helper to create a ComplianceResult for testing."""
    r = ComplianceResult()
    r.person_count = person_count
    r.helmet_detected = helmet
    r.vest_detected = vest
    r.mask_detected = mask
    r.helmet_confidence = helmet_conf if helmet else 0.0
    r.vest_confidence = vest_conf if vest else 0.0
    r.mask_confidence = mask_conf if mask else 0.0
    return r


class TestTemporalValidator:
    """Tests for the temporal validation logic."""

    def test_empty_window_returns_waiting(self):
        """Empty validator returns WAITING status."""
        validator = TemporalValidator(window_size=5, threshold=0.6)
        result = validator.get_result()

        assert result.status == "WAITING"
        assert result.frames_analyzed == 0
        assert result.is_stable is False

    def test_consistent_compliance_detected(self):
        """All frames compliant → stable COMPLIANT result."""
        validator = TemporalValidator(window_size=5, threshold=0.6)

        # Add 5 frames, all fully compliant
        for _ in range(5):
            validator.add_result(make_compliance_result(
                helmet=True, vest=True, mask=True
            ))

        result = validator.get_result()

        assert result.is_stable is True
        assert result.status == "COMPLIANT"
        assert result.helmet_detected is True
        assert result.vest_detected is True
        assert result.mask_detected is True

    def test_consistent_violation_detected(self):
        """Mask missing in all frames → stable NON_COMPLIANT result."""
        validator = TemporalValidator(window_size=5, threshold=0.6)

        for _ in range(5):
            validator.add_result(make_compliance_result(
                helmet=True, vest=True, mask=False
            ))

        result = validator.get_result()

        assert result.is_stable is True
        assert result.status == "NON_COMPLIANT"
        assert result.mask_detected is False
        assert "mask" in result.missing_ppe

    def test_flickering_detection_smoothed(self):
        """
        Mask detected in 2/5 frames (40%) < 60% threshold → mask NOT confirmed.
        This tests that temporary detection glitches are smoothed out.
        """
        validator = TemporalValidator(window_size=5, threshold=0.6)

        # 3 frames missing mask, 2 frames with mask
        validator.add_result(make_compliance_result(helmet=True, vest=True, mask=False))
        validator.add_result(make_compliance_result(helmet=True, vest=True, mask=True))
        validator.add_result(make_compliance_result(helmet=True, vest=True, mask=False))
        validator.add_result(make_compliance_result(helmet=True, vest=True, mask=True))
        validator.add_result(make_compliance_result(helmet=True, vest=True, mask=False))

        result = validator.get_result()

        assert result.is_stable is True
        assert result.mask_detected is False  # Only 2/5 = 40% < 60%
        assert result.status == "NON_COMPLIANT"

    def test_mostly_detected_passes_threshold(self):
        """
        Mask detected in 4/5 frames (80%) >= 60% threshold → mask confirmed.
        """
        validator = TemporalValidator(window_size=5, threshold=0.6)

        validator.add_result(make_compliance_result(helmet=True, vest=True, mask=True))
        validator.add_result(make_compliance_result(helmet=True, vest=True, mask=True))
        validator.add_result(make_compliance_result(helmet=True, vest=True, mask=False))
        validator.add_result(make_compliance_result(helmet=True, vest=True, mask=True))
        validator.add_result(make_compliance_result(helmet=True, vest=True, mask=True))

        result = validator.get_result()

        assert result.is_stable is True
        assert result.mask_detected is True  # 4/5 = 80% >= 60%
        assert result.status == "COMPLIANT"

    def test_no_person_in_majority_returns_waiting(self):
        """If most frames have no person, result is WAITING."""
        validator = TemporalValidator(window_size=5, threshold=0.6)

        for _ in range(4):
            validator.add_result(make_compliance_result(person_count=0))
        validator.add_result(make_compliance_result(person_count=1, helmet=True, vest=True, mask=True))

        result = validator.get_result()
        assert result.status == "WAITING"

    def test_multiple_persons_in_majority(self):
        """If most frames have multiple persons, result is MULTIPLE_PEOPLE."""
        validator = TemporalValidator(window_size=5, threshold=0.6)

        for _ in range(4):
            validator.add_result(make_compliance_result(person_count=3))
        validator.add_result(make_compliance_result(person_count=1))

        result = validator.get_result()
        assert result.status == "MULTIPLE_PEOPLE"

    def test_clear_resets_window(self):
        """Clearing the validator resets to empty state."""
        validator = TemporalValidator(window_size=5, threshold=0.6)

        for _ in range(5):
            validator.add_result(make_compliance_result(helmet=True, vest=True, mask=True))

        assert validator.is_full is True

        validator.clear()

        assert validator.is_full is False
        result = validator.get_result()
        assert result.status == "WAITING"
        assert result.frames_analyzed == 0

    def test_rolling_window_evicts_old_frames(self):
        """Window size is respected — old frames are evicted."""
        validator = TemporalValidator(window_size=3, threshold=0.6)

        # First 3: all compliant
        for _ in range(3):
            validator.add_result(make_compliance_result(helmet=True, vest=True, mask=True))

        # Next 3: mask missing → old compliant frames evicted
        for _ in range(3):
            validator.add_result(make_compliance_result(helmet=True, vest=True, mask=False))

        result = validator.get_result()
        assert result.mask_detected is False  # 0/3 in current window
        assert result.status == "NON_COMPLIANT"

    def test_average_confidence_calculated(self):
        """Average confidence is computed across frames where item was detected."""
        validator = TemporalValidator(window_size=3, threshold=0.6)

        validator.add_result(make_compliance_result(helmet=True, vest=True, mask=True, helmet_conf=0.90))
        validator.add_result(make_compliance_result(helmet=True, vest=True, mask=True, helmet_conf=0.80))
        validator.add_result(make_compliance_result(helmet=True, vest=True, mask=True, helmet_conf=0.70))

        result = validator.get_result()
        assert result.helmet_confidence == pytest.approx(0.80, abs=0.01)

    def test_not_stable_before_window_full(self):
        """Result is not marked stable until window is full."""
        validator = TemporalValidator(window_size=5, threshold=0.6)

        for _ in range(3):
            validator.add_result(make_compliance_result(helmet=True, vest=True, mask=True))

        result = validator.get_result()
        assert result.is_stable is False
        assert result.frames_analyzed == 3
