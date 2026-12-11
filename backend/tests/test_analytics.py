"""
ANZEN Analytics Tests
=====================
Tests for analytics calculation correctness.
Uses a temporary in-memory database.
"""

import pytest
import pytest_asyncio
import json
import aiosqlite
from unittest.mock import patch
from backend import database


@pytest_asyncio.fixture
async def temp_db(tmp_path):
    """Create a temporary database for testing."""
    db_path = str(tmp_path / "test_anzen.db")

    # Patch the DB_PATH to use our temp database
    with patch.object(database, "DB_PATH", db_path):
        # Initialize the database
        async with aiosqlite.connect(db_path) as db:
            await db.execute("""
                CREATE TABLE IF NOT EXISTS inspections (
                    id              INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp       TEXT    NOT NULL,
                    status          TEXT    NOT NULL,
                    helmet_detected INTEGER NOT NULL DEFAULT 0,
                    vest_detected   INTEGER NOT NULL DEFAULT 0,
                    mask_detected   INTEGER NOT NULL DEFAULT 0,
                    missing_ppe     TEXT    DEFAULT '[]',
                    helmet_confidence REAL  DEFAULT 0.0,
                    vest_confidence   REAL  DEFAULT 0.0,
                    mask_confidence   REAL  DEFAULT 0.0,
                    snapshot_path   TEXT    DEFAULT NULL
                )
            """)
            await db.commit()

        yield db_path


@pytest.mark.asyncio
async def test_analytics_empty_database(temp_db):
    """Analytics with no inspections should return all zeros."""
    with patch.object(database, "DB_PATH", temp_db):
        analytics = await database.get_analytics()

    assert analytics["total_inspections"] == 0
    assert analytics["compliant"] == 0
    assert analytics["non_compliant"] == 0
    assert analytics["compliance_rate"] == 0.0
    assert analytics["helmet_violations"] == 0
    assert analytics["vest_violations"] == 0
    assert analytics["mask_violations"] == 0
    assert analytics["recent_trend"] == []


@pytest.mark.asyncio
async def test_analytics_all_compliant(temp_db):
    """All inspections compliant → 100% compliance rate."""
    with patch.object(database, "DB_PATH", temp_db):
        # Insert 5 compliant inspections
        for _ in range(5):
            await database.insert_inspection(
                status="COMPLIANT",
                helmet_detected=True,
                vest_detected=True,
                mask_detected=True,
                missing_ppe=[],
                helmet_confidence=0.9,
                vest_confidence=0.9,
                mask_confidence=0.9,
            )

        analytics = await database.get_analytics()

    assert analytics["total_inspections"] == 5
    assert analytics["compliant"] == 5
    assert analytics["non_compliant"] == 0
    assert analytics["compliance_rate"] == 100.0


@pytest.mark.asyncio
async def test_analytics_mixed_results(temp_db):
    """Mixed compliant and non-compliant → correct counts and rate."""
    with patch.object(database, "DB_PATH", temp_db):
        # 3 compliant
        for _ in range(3):
            await database.insert_inspection(
                status="COMPLIANT",
                helmet_detected=True, vest_detected=True, mask_detected=True,
                missing_ppe=[],
                helmet_confidence=0.9, vest_confidence=0.9, mask_confidence=0.9,
            )

        # 2 non-compliant (mask missing)
        for _ in range(2):
            await database.insert_inspection(
                status="NON_COMPLIANT",
                helmet_detected=True, vest_detected=True, mask_detected=False,
                missing_ppe=["mask"],
                helmet_confidence=0.9, vest_confidence=0.9, mask_confidence=0.0,
            )

        analytics = await database.get_analytics()

    assert analytics["total_inspections"] == 5
    assert analytics["compliant"] == 3
    assert analytics["non_compliant"] == 2
    assert analytics["compliance_rate"] == 60.0
    assert analytics["mask_violations"] == 2
    assert analytics["helmet_violations"] == 0
    assert analytics["vest_violations"] == 0


@pytest.mark.asyncio
async def test_analytics_violation_breakdown(temp_db):
    """Per-PPE violation counts are correct."""
    with patch.object(database, "DB_PATH", temp_db):
        # Violation 1: helmet missing
        await database.insert_inspection(
            status="NON_COMPLIANT",
            helmet_detected=False, vest_detected=True, mask_detected=True,
            missing_ppe=["helmet"],
            helmet_confidence=0.0, vest_confidence=0.9, mask_confidence=0.9,
        )

        # Violation 2: vest + mask missing
        await database.insert_inspection(
            status="NON_COMPLIANT",
            helmet_detected=True, vest_detected=False, mask_detected=False,
            missing_ppe=["vest", "mask"],
            helmet_confidence=0.9, vest_confidence=0.0, mask_confidence=0.0,
        )

        # Violation 3: all missing
        await database.insert_inspection(
            status="NON_COMPLIANT",
            helmet_detected=False, vest_detected=False, mask_detected=False,
            missing_ppe=["helmet", "vest", "mask"],
            helmet_confidence=0.0, vest_confidence=0.0, mask_confidence=0.0,
        )

        analytics = await database.get_analytics()

    assert analytics["helmet_violations"] == 2  # Violations 1 and 3
    assert analytics["vest_violations"] == 2    # Violations 2 and 3
    assert analytics["mask_violations"] == 2    # Violations 2 and 3


@pytest.mark.asyncio
async def test_violations_filter_by_ppe(temp_db):
    """Filtering violations by PPE type works correctly."""
    with patch.object(database, "DB_PATH", temp_db):
        # Violation with helmet missing
        await database.insert_inspection(
            status="NON_COMPLIANT",
            helmet_detected=False, vest_detected=True, mask_detected=True,
            missing_ppe=["helmet"],
            helmet_confidence=0.0, vest_confidence=0.9, mask_confidence=0.9,
        )

        # Violation with mask missing
        await database.insert_inspection(
            status="NON_COMPLIANT",
            helmet_detected=True, vest_detected=True, mask_detected=False,
            missing_ppe=["mask"],
            helmet_confidence=0.9, vest_confidence=0.9, mask_confidence=0.0,
        )

        # Filter for helmet violations
        helmet_violations = await database.get_violations(ppe_filter="helmet")
        assert len(helmet_violations) == 1
        assert "helmet" in helmet_violations[0]["missing_ppe"]

        # Filter for mask violations
        mask_violations = await database.get_violations(ppe_filter="mask")
        assert len(mask_violations) == 1
        assert "mask" in mask_violations[0]["missing_ppe"]

        # All violations
        all_violations = await database.get_violations()
        assert len(all_violations) == 2


@pytest.mark.asyncio
async def test_recent_trend_order(temp_db):
    """Recent trend returns inspections in chronological order."""
    with patch.object(database, "DB_PATH", temp_db):
        await database.insert_inspection(
            status="COMPLIANT",
            helmet_detected=True, vest_detected=True, mask_detected=True,
            missing_ppe=[],
            helmet_confidence=0.9, vest_confidence=0.9, mask_confidence=0.9,
        )
        await database.insert_inspection(
            status="NON_COMPLIANT",
            helmet_detected=True, vest_detected=True, mask_detected=False,
            missing_ppe=["mask"],
            helmet_confidence=0.9, vest_confidence=0.9, mask_confidence=0.0,
        )

        analytics = await database.get_analytics()

    trend = analytics["recent_trend"]
    assert len(trend) == 2
    # Chronological order: first inserted should come first
    assert trend[0]["status"] == "COMPLIANT"
    assert trend[1]["status"] == "NON_COMPLIANT"
