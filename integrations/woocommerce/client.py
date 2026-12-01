"""
JTech Tally Bridge - WooCommerce integration (STUB)

Syncs WooCommerce orders to Tally Sales vouchers.

Tier: Business
Feature flag: woocommerce_sync

IMPLEMENTATION STATUS: STUB
Requires:
- WooCommerce store URL
- REST API consumer key + secret
"""

import os
from config.logging_config import get_logger

log = get_logger(__name__)


def is_configured() -> bool:
    return bool(
        os.environ.get("WOOCOMMERCE_URL") and
        os.environ.get("WOOCOMMERCE_CONSUMER_KEY")
    )


def sync_orders(date_from=None, date_to=None) -> dict:
    """Pull WooCommerce orders and create Sales vouchers in Tally."""

    if not is_configured():
        return {"error": "WooCommerce not configured"}

    # TODO: implement
    # - GET /wp-json/wc/v3/orders
    # - For each order, map to Sales voucher
    # - Line items -> inventory allocations
    # - Tax lines -> CGST/SGST/IGST allocations
    log.info("[STUB] WooCommerce sync_orders called")
    return {"stub": True}
