"""
JTech Tally Bridge - TDS quarterly returns (STUB)

Generates 24Q (salary), 26Q (non-salary), 27Q (NRI) return data
in TRACES-compatible Excel format.

Tier: Enterprise
Feature flag: tds_returns

IMPLEMENTATION STATUS: STUB
Requires:
- Ledger master extended with tds_section, tds_threshold, tds_rate
- Challan mapping (BSR + serial number)
"""

from datetime import date
from config.logging_config import get_logger

log = get_logger(__name__)


TDS_SECTIONS = {
    "194C": {"description": "Payment to contractor", "threshold": 100000, "rate": 1.0},
    "194H": {"description": "Commission", "threshold": 15000, "rate": 5.0},
    "194I": {"description": "Rent", "threshold": 240000, "rate": 10.0},
    "194J": {"description": "Professional fees", "threshold": 30000, "rate": 10.0},
    "194Q": {"description": "Purchase of goods", "threshold": 5000000, "rate": 0.1},
}


def generate_quarterly_return(quarter: str, financial_year: str,
                              return_type: str = "26Q") -> dict:
    """
    Generate TDS quarterly return data.

    Args:
        quarter: 'Q1' / 'Q2' / 'Q3' / 'Q4'
        financial_year: e.g. '2024-25'
        return_type: '24Q' / '26Q' / '27Q'
    """

    log.info(
        "[STUB] TDS return generation: %s %s %s",
        return_type, quarter, financial_year,
    )

    # TODO: implement
    # - For each deductee, sum TDS deducted in quarter
    # - Map challans (BSR code + serial number)
    # - Format per TRACES Excel template
    # - Section-wise summary
    return {
        "stub": True,
        "return_type": return_type,
        "quarter": quarter,
        "financial_year": financial_year,
        "sections": list(TDS_SECTIONS.keys()),
    }
