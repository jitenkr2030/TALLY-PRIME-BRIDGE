"""
JTech Tally Bridge - Payroll integration (STUB)

Tier: Enterprise
Feature flag: payroll_integration

IMPLEMENTATION STATUS: STUB
"""

from config.logging_config import get_logger

log = get_logger(__name__)


def import_payroll_data(file_path) -> dict:
    """Import payroll data from external payroll software."""
    log.info("[STUB] Payroll import")
    return {"stub": True}


def generate_salary_vouchers(month, year) -> dict:
    """Auto-generate salary payment vouchers from payroll data."""
    log.info("[STUB] Salary vouchers for %s/%s", month, year)
    return {"stub": True}
