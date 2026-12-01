"""
JTech Tally Bridge - Sentry error monitoring (STUB)

Tier: Enterprise
Feature flag: sentry_monitoring

IMPLEMENTATION STATUS: STUB
Requires:
- sentry-sdk package
- Sentry DSN from sentry.io
"""

import os
from config.logging_config import get_logger

log = get_logger(__name__)


def init_sentry() -> bool:
    """Initialize Sentry SDK if DSN is configured."""

    dsn = os.environ.get("SENTRY_DSN")
    if not dsn:
        log.info("Sentry DSN not set, skipping init")
        return False

    # TODO: implement
    # import sentry_sdk
    # sentry_sdk.init(dsn=dsn, traces_sample_rate=0.1)
    log.info("[STUB] Sentry init called with DSN")
    return True
