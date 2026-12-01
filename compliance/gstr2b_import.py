"""
JTech Tally Bridge - GSTR-2B JSON import (STUB)

GSTR-2B is the auto-drafted ITC statement from the GST portal.
This module imports the JSON download and reconciles against
purchase vouchers in the bridge.

Tier: Business
Feature flag: report_gstr2b_recon

IMPLEMENTATION STATUS: STUB (JSON parser partial)
Requires:
- GSTR-2B JSON downloaded from gst.gov.in manually
- File format: GST2B_<gstin>_<month>.json
"""

import json
from pathlib import Path
from datetime import datetime
from config.logging_config import get_logger

log = get_logger(__name__)


def import_gstr2b_json(file_path) -> dict:
    """Import a GSTR-2B JSON file."""

    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"GSTR-2B file not found: {file_path}")

    with open(path) as f:
        data = json.load(f)

    # TODO: parse the official GSTR-2B JSON schema
    # - Extract b2b invoices
    # - Extract b2ba (amended)
    # - Extract cdnr (credit/debit notes)
    # - Extract cdnra
    # - Extract nil supplies
    # - Extract itc availability

    log.info("[STUB] GSTR-2B JSON import from %s", file_path)
    return {
        "stub": True,
        "file": str(file_path),
        "data_keys": list(data.keys()) if isinstance(data, dict) else [],
        "message": "Parser implementation needed for full GSTR-2B schema",
    }


def reconcile_with_purchases(gstr2b_data) -> dict:
    """Match GSTR-2B entries against purchase vouchers in DB."""

    # TODO: implement
    # - For each GSTR-2B invoice, find matching Purchase voucher
    #   by (supplier_gstin, invoice_number, invoice_date)
    # - Categories: matched, mismatched_amount, missing_in_books, missing_in_2b
    return {
        "stub": True,
        "matched": 0,
        "mismatched": 0,
        "missing_in_books": 0,
        "missing_in_2b": 0,
    }
