"""
ANZEN Database Module
=====================
SQLite database operations using aiosqlite for async compatibility with FastAPI.
Stores inspection records — one record per completed inspection session.
"""

import aiosqlite
import json
from datetime import datetime
from pathlib import Path
from backend.config import settings


# Resolve absolute database path
DB_PATH = settings.get_absolute_db_path()


async def init_db():
    """
    Initialize the database: create tables if they don't exist.
    Called once at application startup.
    """
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    async with aiosqlite.connect(str(DB_PATH)) as db:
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


async def insert_inspection(
    status: str,
    helmet_detected: bool,
    vest_detected: bool,
    mask_detected: bool,
    missing_ppe: list[str],
    helmet_confidence: float,
    vest_confidence: float,
    mask_confidence: float,
    snapshot_path: str | None = None,
) -> int:
    """
    Insert a completed inspection record into the database.
    Returns the new inspection ID.
    """
    async with aiosqlite.connect(str(DB_PATH)) as db:
        cursor = await db.execute(
            """
            INSERT INTO inspections (
                timestamp, status,
                helmet_detected, vest_detected, mask_detected,
                missing_ppe,
                helmet_confidence, vest_confidence, mask_confidence,
                snapshot_path
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                datetime.now().isoformat(),
                status,
                int(helmet_detected),
                int(vest_detected),
                int(mask_detected),
                json.dumps(missing_ppe),
                round(helmet_confidence, 4),
                round(vest_confidence, 4),
                round(mask_confidence, 4),
                snapshot_path,
            ),
        )
        await db.commit()
        return cursor.lastrowid


async def get_inspections(limit: int = 100, offset: int = 0) -> list[dict]:
    """Retrieve inspection records, most recent first."""
    async with aiosqlite.connect(str(DB_PATH)) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM inspections ORDER BY id DESC LIMIT ? OFFSET ?",
            (limit, offset),
        )
        rows = await cursor.fetchall()
        return [_row_to_dict(row) for row in rows]


async def get_violations(
    limit: int = 100,
    offset: int = 0,
    ppe_filter: str | None = None,
) -> list[dict]:
    """
    Retrieve non-compliant inspections.
    Optional ppe_filter: 'helmet', 'vest', or 'mask' to filter by specific missing PPE.
    """
    async with aiosqlite.connect(str(DB_PATH)) as db:
        db.row_factory = aiosqlite.Row

        if ppe_filter and ppe_filter in ("helmet", "vest", "mask"):
            # Filter violations where specific PPE was missing
            cursor = await db.execute(
                """
                SELECT * FROM inspections
                WHERE status = 'NON_COMPLIANT' AND missing_ppe LIKE ?
                ORDER BY id DESC LIMIT ? OFFSET ?
                """,
                (f'%"{ppe_filter}"%', limit, offset),
            )
        else:
            cursor = await db.execute(
                """
                SELECT * FROM inspections
                WHERE status = 'NON_COMPLIANT'
                ORDER BY id DESC LIMIT ? OFFSET ?
                """,
                (limit, offset),
            )

        rows = await cursor.fetchall()
        return [_row_to_dict(row) for row in rows]


async def get_analytics() -> dict:
    """
    Calculate analytics from all inspection records.
    Returns totals, compliance rate, and per-PPE violation counts.
    """
    async with aiosqlite.connect(str(DB_PATH)) as db:
        # Total inspections
        cursor = await db.execute("SELECT COUNT(*) FROM inspections")
        total = (await cursor.fetchone())[0]

        # Compliant count
        cursor = await db.execute(
            "SELECT COUNT(*) FROM inspections WHERE status = 'COMPLIANT'"
        )
        compliant = (await cursor.fetchone())[0]

        # Non-compliant count
        non_compliant = total - compliant

        # Compliance rate
        compliance_rate = (compliant / total * 100) if total > 0 else 0.0

        # Per-PPE violation counts (how many inspections had each PPE missing)
        helmet_violations = 0
        vest_violations = 0
        mask_violations = 0

        cursor = await db.execute(
            "SELECT missing_ppe FROM inspections WHERE status = 'NON_COMPLIANT'"
        )
        rows = await cursor.fetchall()
        for row in rows:
            missing = json.loads(row[0]) if row[0] else []
            if "helmet" in missing:
                helmet_violations += 1
            if "vest" in missing:
                vest_violations += 1
            if "mask" in missing:
                mask_violations += 1

        # Recent trend: last 10 inspections with their status
        cursor = await db.execute(
            "SELECT id, timestamp, status FROM inspections ORDER BY id DESC LIMIT 10"
        )
        trend_rows = await cursor.fetchall()
        recent_trend = [
            {"id": r[0], "timestamp": r[1], "status": r[2]}
            for r in reversed(trend_rows)  # chronological order
        ]

        return {
            "total_inspections": total,
            "compliant": compliant,
            "non_compliant": non_compliant,
            "compliance_rate": round(compliance_rate, 1),
            "helmet_violations": helmet_violations,
            "vest_violations": vest_violations,
            "mask_violations": mask_violations,
            "recent_trend": recent_trend,
        }


def _row_to_dict(row) -> dict:
    """Convert an aiosqlite Row to a dictionary, parsing JSON fields."""
    d = dict(row)
    # Parse the missing_ppe JSON string back to a list
    if "missing_ppe" in d and isinstance(d["missing_ppe"], str):
        try:
            d["missing_ppe"] = json.loads(d["missing_ppe"])
        except json.JSONDecodeError:
            d["missing_ppe"] = []
    # Convert integer booleans back to Python booleans
    for key in ("helmet_detected", "vest_detected", "mask_detected"):
        if key in d:
            d[key] = bool(d[key])
    return d
