"""
JTech Tally Bridge - Anomaly detection in voucher patterns

Flags vouchers whose amount is unusually large compared to the
historical baseline for that ledger/party.

Method:
- For each (party, voucher_type) pair, compute mean and std-dev
  of historical voucher amounts.
- Flag vouchers whose amount exceeds mean + 3*std-dev (z-score > 3).

Tier: Business
"""

from datetime import datetime
from typing import List

from core.company_context import get_current_company_id
from storage.database import get_connection
from config.logging_config import get_logger

log = get_logger(__name__)


def detect_anomalies(min_history=10, z_threshold=3.0):
    """
    Find anomalous vouchers.

    Args:
        min_history: minimum number of vouchers per group to compute baseline
        z_threshold: flag vouchers with z-score > this value
    """

    company_id = get_current_company_id()

    with get_connection() as conn:
        rows = [dict(r) for r in conn.execute(
            """
            SELECT id, voucher_type, voucher_number, voucher_date,
                   party, amount
            FROM vouchers
            WHERE company_id = ?
            ORDER BY voucher_date
            """,
            (company_id,),
        ).fetchall()]

    if len(rows) < min_history:
        return {
            "company_id": company_id,
            "total_vouchers": len(rows),
            "anomalies": [],
            "count": 0,
            "note": "Insufficient history for anomaly detection.",
        }

    # Group by (party, voucher_type)
    from statistics import mean, stdev
    groups = {}
    for r in rows:
        key = (r["party"] or "(no party)", r["voucher_type"])
        groups.setdefault(key, []).append(r)

    anomalies = []
    for (party, vtype), group in groups.items():
        if len(group) < min_history:
            continue

        amounts = [abs(r["amount"] or 0) for r in group if r["amount"]]
        if len(amounts) < min_history:
            continue

        mu = mean(amounts)
        sigma = stdev(amounts) if len(amounts) > 1 else 0
        if sigma == 0:
            continue

        # Skip the most recent entries (they're being tested, not used for baseline)
        # Actually use all - the last entry is included in baseline too
        for r in group:
            amt = abs(r["amount"] or 0)
            if mu == 0:
                continue
            z = (amt - mu) / sigma
            if abs(z) > z_threshold:
                anomalies.append({
                    "voucher_id": r["id"],
                    "voucher_type": r["voucher_type"],
                    "voucher_number": r["voucher_number"],
                    "voucher_date": r["voucher_date"],
                    "party": r["party"],
                    "amount": r["amount"],
                    "mean_amount": round(mu, 2),
                    "std_dev": round(sigma, 2),
                    "z_score": round(z, 2),
                    "severity": (
                        "critical" if abs(z) > 5
                        else "high" if abs(z) > 4
                        else "medium"
                    ),
                    "group_size": len(group),
                })

    anomalies.sort(key=lambda a: -abs(a["z_score"]))

    return {
        "company_id": company_id,
        "total_vouchers": len(rows),
        "groups_analyzed": sum(1 for g in groups.values() if len(g) >= min_history),
        "anomalies": anomalies,
        "count": len(anomalies),
        "z_threshold": z_threshold,
        "note": (
            f"Statistical baseline: mean ± {z_threshold}σ per (party, voucher_type). "
            "Review flagged vouchers for potential fraud or error."
        ),
    }
