"""
JTech Tally Bridge - Paytm Business integration (STUB)

Syncs Paytm/UPI payments to Tally.

Tier: Business
Feature flag: paytm_sync

IMPLEMENTATION STATUS: STUB
"""

import os
from config.logging_config import get_logger

log = get_logger(__name__)


def is_configured() -> bool:
    return bool(os.environ.get("PAYTM_MERCHANT_ID"))


def sync_payments(date_from=None, date_to=None) -> dict:
    if not is_configured():
        return {"error": "Paytm not configured"}
    log.info("[STUB] Paytm sync called")
    return {"stub": True}
