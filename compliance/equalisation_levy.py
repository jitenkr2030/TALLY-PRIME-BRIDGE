"""
JTech Tally Bridge - Equalisation levy (STUB)

Tier: Enterprise
Feature flag: equalisation_levy

IMPLEMENTATION STATUS: STUB
Equalisation levy = 2% on digital ads / online services from non-residents.
"""

from config.logging_config import get_logger

log = get_logger(__name__)


def calculate_equalisation_levy(financial_year: str) -> dict:
    log.info("[STUB] Equalisation levy for FY %s", financial_year)
    return {"stub": True, "rate": 0.02, "financial_year": financial_year}
