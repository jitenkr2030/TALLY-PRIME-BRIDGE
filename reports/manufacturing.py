"""
JTech Tally Bridge - Manufacturing journal (STUB)

Tier: Enterprise
Feature flag: manufacturing_bom

IMPLEMENTATION STATUS: STUB
"""

from config.logging_config import get_logger

log = get_logger(__name__)


def generate_manufacturing_journal(bom_id: int, qty: float) -> dict:
    """Create manufacturing journal voucher from BOM."""
    log.info("[STUB] Manufacturing journal")
    return {"stub": True}


def get_wip_summary(as_on=None) -> dict:
    """Work-in-progress summary."""
    return {"stub": True}
