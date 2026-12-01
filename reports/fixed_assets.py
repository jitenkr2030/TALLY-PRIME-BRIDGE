"""
JTech Tally Bridge - Fixed asset register (STUB)

Tier: Enterprise
Feature flag: fixed_asset_register

IMPLEMENTATION STATUS: STUB
"""

from config.logging_config import get_logger

log = get_logger(__name__)


def generate_fixed_asset_register(as_on=None) -> dict:
    log.info("[STUB] Fixed asset register")
    return {"stub": True}


def calculate_depreciation(financial_year: str, method="slm") -> dict:
    """Calculate depreciation (Straight Line / WDV)."""
    log.info("[STUB] Depreciation calc")
    return {"stub": True, "method": method}
