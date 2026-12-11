"""
ANZEN Analytics Route
=====================
Provides aggregated analytics from inspection data.
"""

from fastapi import APIRouter
from backend import database

router = APIRouter(prefix="/api")


@router.get("/analytics")
async def get_analytics():
    """
    Get aggregated analytics data.

    Returns:
        - total_inspections: Total number of inspections
        - compliant: Number of compliant inspections
        - non_compliant: Number of non-compliant inspections
        - compliance_rate: Percentage of compliant inspections
        - helmet_violations: Inspections with missing helmet
        - vest_violations: Inspections with missing vest
        - mask_violations: Inspections with missing mask
        - recent_trend: Last 10 inspections with status

    All data comes from the database. No fake/hardcoded values.
    If there are no inspections yet, all counts will be 0.
    """
    analytics = await database.get_analytics()
    return analytics
