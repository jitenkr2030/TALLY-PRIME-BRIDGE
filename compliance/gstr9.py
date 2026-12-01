"""
JTech Tally Bridge - GSTR-9 annual return (STUB)

Tier: Enterprise
Feature flag: gstr9_annual

IMPLEMENTATION STATUS: STUB
"""

from datetime import date
from config.logging_config import get_logger

log = get_logger(__name__)


def generate_gstr9(financial_year: str) -> dict:
    """Generate GSTR-9 annual return for the FY."""

    log.info("[STUB] GSTR-9 for FY %s", financial_year)

    # TODO: aggregate all monthly GSTR-1 + GSTR-3B data for the FY
    # - Section 4: Annual outward supplies
    # - Section 5: Annual inward supplies
    # - Section 6: ITC details
    # - Section 7: Tax paid
    # - Section 8: Late fee
    # - Section 9: Refunds

    return {
        "stub": True,
        "financial_year": financial_year,
        "sections": ["4", "5", "6", "7", "8", "9"],
        "message": "Aggregation logic needs implementation",
    }
