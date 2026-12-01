"""
JTech Tally Bridge - Shopify integration (STUB)

Tier: Business
Feature flag: shopify_sync

IMPLEMENTATION STATUS: STUB
"""

import os
from config.logging_config import get_logger

log = get_logger(__name__)


def is_configured() -> bool:
    return bool(os.environ.get("SHOPIFY_SHOP_URL"))


def sync_orders(date_from=None, date_to=None) -> dict:
    if not is_configured():
        return {"error": "Shopify not configured"}
    log.info("[STUB] Shopify sync_orders called")
    return {"stub": True}
