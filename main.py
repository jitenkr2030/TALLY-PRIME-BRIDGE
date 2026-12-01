"""
JTech Tally Bridge - Command-line entry point

Usage examples:
    python main.py sync-companies
    python main.py list-companies
    python main.py select-company 2
    python main.py read-ledgers
    python main.py read-all-masters                # runs all 9 master readers in parallel
    python main.py read-vouchers                   # incremental (from last sync)
    python main.py read-vouchers --from 2024-04-01 --to 2025-03-31
    python main.py trial-balance
    python main.py export-excel trial-balance --out tb.xlsx
    python main.py gstr1 --from 2024-04-01 --to 2025-03-31
    python main.py aging --as-on 2025-03-31
    python main.py sync-history
    python main.py data-freshness
"""

import argparse
import sys
from datetime import datetime

from config.logging_config import get_logger

log = get_logger("main")


def _parse_date(value):
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            f"Invalid date '{value}'. Use YYYY-MM-DD."
        ) from exc


def build_parser():
    parser = argparse.ArgumentParser(
        prog="jtech-tally-bridge",
        description="JTech Tally Bridge - read-only TallyPrime connector",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # Phase 1 - companies
    sub.add_parser("sync-companies", help="Discover and store companies from Tally")
    sub.add_parser("list-companies", help="List companies in registry")
    p_sel = sub.add_parser("select-company", help="Select active company by ID")
    p_sel.add_argument("company_id", type=int)
    sub.add_parser("show-context", help="Show currently selected company")

    # Phase 2 - masters
    sub.add_parser("read-ledgers", help="Read Ledger master")
    sub.add_parser("read-groups", help="Read Group master")
    sub.add_parser("read-voucher-types", help="Read Voucher Type master")
    sub.add_parser("read-stock-groups", help="Read Stock Group master")
    sub.add_parser("read-stock-items", help="Read Stock Item master")
    sub.add_parser("read-uom", help="Read Unit of Measurement master")
    sub.add_parser("read-cost-centres", help="Read Cost Centre master")
    sub.add_parser("read-cost-categories", help="Read Cost Category master")
    sub.add_parser("read-godowns", help="Read Godown master")
    sub.add_parser("read-all-masters", help="Read every master for current company")

    # Phase 3 - transactions
    p_vou = sub.add_parser("read-vouchers", help="Read vouchers (incremental by default)")
    p_vou.add_argument("--from", dest="date_from", type=_parse_date,
                       help="Start date. If omitted, uses last_voucher_sync_at + 1 day.")
    p_vou.add_argument("--to", dest="date_to", type=_parse_date)
    p_vou.add_argument("--type", dest="voucher_type", help="Filter by voucher type name")

    sub.add_parser("read-all-vouchers", help="Read all vouchers for current FY")

    # Phase 4 - reports
    p_rep = sub.add_parser("trial-balance", help="Generate Trial Balance")
    p_rep.add_argument("--from", dest="date_from", type=_parse_date)
    p_rep.add_argument("--to", dest="date_to", type=_parse_date)

    p_pl = sub.add_parser("profit-loss", help="Generate Profit & Loss")
    p_pl.add_argument("--from", dest="date_from", type=_parse_date)
    p_pl.add_argument("--to", dest="date_to", type=_parse_date)

    p_bs = sub.add_parser("balance-sheet", help="Generate Balance Sheet")
    p_bs.add_argument("--as-on", dest="as_on", type=_parse_date)

    p_db = sub.add_parser("day-book", help="Day book for a date range")
    p_db.add_argument("--from", dest="date_from", type=_parse_date, required=True)
    p_db.add_argument("--to", dest="date_to", type=_parse_date, required=True)

    p_ls = sub.add_parser("ledger-statement", help="Ledger statement")
    p_ls.add_argument("ledger_name")
    p_ls.add_argument("--from", dest="date_from", type=_parse_date, required=True)
    p_ls.add_argument("--to", dest="date_to", type=_parse_date, required=True)

    sub.add_parser("gst-summary", help="GST summary report")

    # Tier 2.6 - aging
    p_aging = sub.add_parser("aging", help="Aging analysis (debtors/creditors)")
    p_aging.add_argument("--as-on", dest="as_on", type=_parse_date)
    p_aging.add_argument("--party-type", dest="party_type",
                         choices=["debtors", "creditors", "both"], default="both")

    # Tier 2.8 - GSTR-1 / GSTR-3B
    p_g1 = sub.add_parser("gstr1", help="Generate GSTR-1 outward supplies report")
    p_g1.add_argument("--from", dest="date_from", type=_parse_date)
    p_g1.add_argument("--to", dest="date_to", type=_parse_date)

    p_g3 = sub.add_parser("gstr3b", help="Generate GSTR-3B monthly summary")
    p_g3.add_argument("--from", dest="date_from", type=_parse_date)
    p_g3.add_argument("--to", dest="date_to", type=_parse_date)

    sub.add_parser("reconcile", help="Run data validation and reconciliation")

    # Wave 2/3 - Pro/Business reports
    p_ageing_stock = sub.add_parser("stock-ageing", help="Stock ageing analysis")
    p_ageing_stock.add_argument("--as-on", dest="as_on", type=_parse_date)

    p_compliance = sub.add_parser("compliance-calendar", help="Statutory due dates calendar")
    p_compliance.add_argument("--days-ahead", type=int, default=90)

    p_cc_pl = sub.add_parser("cost-centre-pl", help="Cost centre-wise P&L")
    p_cc_pl.add_argument("--from", dest="date_from", type=_parse_date)
    p_cc_pl.add_argument("--to", dest="date_to", type=_parse_date)

    p_cf = sub.add_parser("cash-flow", help="Cash flow statement")
    p_cf.add_argument("--from", dest="date_from", type=_parse_date)
    p_cf.add_argument("--to", dest="date_to", type=_parse_date)

    p_comp = sub.add_parser("comparative-pl", help="Comparative P&L (two periods)")
    p_comp.add_argument("--p1-from", dest="p1_from", type=_parse_date, required=True)
    p_comp.add_argument("--p1-to", dest="p1_to", type=_parse_date, required=True)
    p_comp.add_argument("--p2-from", dest="p2_from", type=_parse_date, required=True)
    p_comp.add_argument("--p2-to", dest="p2_to", type=_parse_date, required=True)

    p_budget = sub.add_parser("budget-variance", help="Budget vs Actual")
    p_budget.add_argument("--fy", help="Financial year, e.g. 2024-25")
    p_budget.add_argument("--month", type=int, help="Month 1-12")

    # Pro tier - Purchase analysis (full FY)
    p_pa = sub.add_parser("purchase-analysis", help="Full-year purchase analysis")
    p_pa.add_argument("--fy", help="Financial year e.g. 2025-26 (default: current FY)")
    p_pa.add_argument("--supplier", help="Filter by supplier name (substring match)")
    p_pa.add_argument("--item", help="Filter by stock item name (substring match)")

    # Tier A - Quick wins
    p_cheque = sub.add_parser("cheque-print", help="Print cheque PDF for a Payment voucher")
    p_cheque.add_argument("voucher_id", type=int)
    p_cheque.add_argument("--bank", default="standard",
                          choices=["hdfc", "icici", "sbi", "axis", "kotak", "standard"])
    p_cheque.add_argument("--out", default=None, help="Output PDF path")

    sub.add_parser("cheque-banks", help="List supported bank cheque layouts")

    p_barcode = sub.add_parser("barcodes", help="Generate barcodes PDF for stock items")
    p_barcode.add_argument("--type", default="code128",
                           choices=["code128", "ean13"])
    p_barcode.add_argument("--out", default=None, help="Output PDF path")
    p_barcode.add_argument("--single", default=None,
                           help="Generate single barcode PNG for given code")

    p_price = sub.add_parser("price-list", help="Generate item price list")
    p_price.add_argument("--category", default=None, help="Filter by stock group")
    p_price.add_argument("--no-gst", action="store_true",
                         help="Exclude GST-inclusive prices")

    p_godown_t = sub.add_parser("godown-transfers", help="Stock transfer report")
    p_godown_t.add_argument("--from", dest="date_from", type=_parse_date)
    p_godown_t.add_argument("--to", dest="date_to", type=_parse_date)

    p_godown_s = sub.add_parser("godown-stock", help="Godown-wise stock summary")
    p_godown_s.add_argument("--as-on", dest="as_on", type=_parse_date)

    p_gstin = sub.add_parser("validate-gstin", help="Validate a GSTIN")
    p_gstin.add_argument("gstin")
    p_gstin_b = sub.add_parser("validate-gstin-batch", help="Validate multiple GSTINs")
    p_gstin_b.add_argument("gstin_list", nargs="+")

    p_ratio = sub.add_parser("ratio-analysis", help="Financial ratio analysis")
    p_ratio.add_argument("--as-on", dest="as_on", type=_parse_date)
    p_ratio.add_argument("--from", dest="date_from", type=_parse_date)
    p_ratio.add_argument("--to", dest="date_to", type=_parse_date)

    sub.add_parser("mis-dashboard", help="MIS dashboard with KPIs")

    p_lock = sub.add_parser("voucher-lock", help="Lock a voucher")
    p_lock.add_argument("voucher_id", type=int)
    p_lock.add_argument("--by", default="cli")
    p_unlock = sub.add_parser("voucher-unlock", help="Unlock a voucher")
    p_unlock.add_argument("voucher_id", type=int)
    sub.add_parser("voucher-locked", help="List locked vouchers")
    p_lockp = sub.add_parser("voucher-lock-period", help="Lock all vouchers up to a date")
    p_lockp.add_argument("--date-to", dest="date_to", type=_parse_date, required=True)
    p_lockp.add_argument("--by", default="admin")

    p_imp = sub.add_parser("import-excel", help="Import vouchers from Excel")
    p_imp.add_argument("file", help="Path to .xlsx file")
    p_imp.add_argument("--dry-run", action="store_true", help="Validate only")
    p_imp.add_argument("--write-to-tally", action="store_true",
                       help="Push vouchers to TallyPrime (CREATE)")
    p_imp.add_argument("--no-confirm", action="store_true",
                       help="Skip confirmation for Tally write")
    sub.add_parser("import-template", help="Generate Excel import template")

    p_xml_imp = sub.add_parser("import-xml", help="Import vouchers from Tally XML/JSON")
    p_xml_imp.add_argument("file", help="Path to .xml or .json file")
    p_xml_imp.add_argument("--dry-run", action="store_true")
    p_xml_imp.add_argument("--write-to-tally", action="store_true",
                           help="Push vouchers to TallyPrime (CREATE)")

    # Tally Write-Back commands
    p_write = sub.add_parser("tally-write", help="Write a single voucher to Tally")
    p_write.add_argument("--type", required=True,
                         choices=["Sales", "Purchase", "Receipt", "Payment", "Journal"])
    p_write.add_argument("--number", required=True, help="Voucher number")
    p_write.add_argument("--date", required=True, help="YYYY-MM-DD")
    p_write.add_argument("--party", help="Party ledger name")
    p_write.add_argument("--amount", type=float, required=True)
    p_write.add_argument("--debit-ledger", help="For Journal type")
    p_write.add_argument("--credit-ledger", help="For Journal type")
    p_write.add_argument("--sales-ledger", default="Sales")
    p_write.add_argument("--purchase-ledger", default="Purchases")
    p_write.add_argument("--bank-ledger", default="Bank A/C")
    p_write.add_argument("--narration", default="")
    p_write.add_argument("--dry-run", action="store_true")
    p_write.add_argument("--no-confirm", action="store_true",
                         help="Skip confirmation prompt")

    sub.add_parser("recurring-run", help="Generate due recurring vouchers in Tally")
    p_rec_create = sub.add_parser("recurring-create", help="Create recurring voucher template")
    p_rec_create.add_argument("name")
    p_rec_create.add_argument("--type", default="Journal")
    p_rec_create.add_argument("--amount", type=float, required=True)
    p_rec_create.add_argument("--debit-ledger", required=True)
    p_rec_create.add_argument("--credit-ledger", required=True)
    p_rec_create.add_argument("--frequency", default="monthly",
                              choices=["daily", "weekly", "monthly", "quarterly", "yearly"])
    p_rec_create.add_argument("--day", type=int, default=1)
    p_rec_create.add_argument("--narration", default="")
    sub.add_parser("recurring-list", help="List recurring voucher templates")

    p_ocr = sub.add_parser("ocr-scan", help="Scan bill/invoice → create voucher in Tally")
    p_ocr.add_argument("file", help="Path to PDF/image file")
    p_ocr.add_argument("--write-to-tally", action="store_true")
    p_ocr.add_argument("--dry-run", action="store_true")

    p_bank_tally = sub.add_parser("import-bank-tally",
                                   help="Import bank statement → create vouchers in Tally")
    p_bank_tally.add_argument("file")
    p_bank_tally.add_argument("--bank-ledger", default="Bank A/C")
    p_bank_tally.add_argument("--dry-run", action="store_true")
    p_bank_tally.add_argument("--no-confirm", action="store_true")

    # Tier B - Medium effort features
    sub.add_parser("batch-tracking", help="Batch & expiry tracking report")
    p_batch_alerts = sub.add_parser("batch-expiry-alerts", help="Batches expiring soon")
    p_batch_alerts.add_argument("--days", type=int, default=30)
    sub.add_parser("pharma-batches", help="Pharma batch report with MRP focus")

    p_neft = sub.add_parser("neft-rtgs", help="Extract NEFT/RTGS references")
    p_neft.add_argument("--from", dest="date_from", type=_parse_date)
    p_neft.add_argument("--to", dest="date_to", type=_parse_date)

    p_bwo = sub.add_parser("bill-wise-outstanding", help="Bill-by-bill outstanding")
    p_bwo.add_argument("--party-type", choices=["debtors", "creditors"],
                       default="debtors")
    p_bwo.add_argument("--as-on", dest="as_on", type=_parse_date)

    p_remind = sub.add_parser("payment-reminders", help="Send payment reminders")
    p_remind.add_argument("--channels", nargs="+",
                          choices=["whatsapp", "sms", "email"],
                          default=["whatsapp"])
    p_remind.add_argument("--dry-run", action="store_true")
    p_remind.add_argument("--credit-period", type=int, default=30)

    p_hsn = sub.add_parser("hsn-suggest", help="Auto-suggest HSN codes")
    p_hsn.add_argument("--item", help="Suggest for one item")
    sub.add_parser("hsn-master", help="List built-in HSN master")

    p_wf = sub.add_parser("voucher-workflow", help="Voucher approval workflow")
    p_wf.add_argument("voucher_id", type=int)
    p_wf.add_argument("action", choices=["submit", "approve", "reject", "post",
                                           "status", "reset-to-draft"])
    p_wf.add_argument("--by", default="cli")
    p_wf.add_argument("--note", default=None)
    sub.add_parser("pending-approvals", help="List vouchers awaiting approval")
    sub.add_parser("workflow-summary", help="Approval workflow summary")

    p_editlog = sub.add_parser("edit-log", help="View edit log")
    p_editlog.add_argument("--entity-type", default=None)
    p_editlog.add_argument("--field", default=None)
    p_editlog.add_argument("--limit", type=int, default=50)

    p_perms = sub.add_parser("grant-permission", help="Grant user permission")
    p_perms.add_argument("username")
    p_perms.add_argument("--module", required=True)
    p_perms.add_argument("--level", choices=["none", "view", "edit", "admin"],
                         default="view")
    p_perms.add_argument("--by", default="admin")
    p_perms_role = sub.add_parser("grant-role", help="Grant default role permissions")
    p_perms_role.add_argument("username")
    p_perms_role.add_argument("--role", choices=["admin", "accountant", "viewer", "auditor"],
                              required=True)
    sub.add_parser("permission-matrix", help="Show all user permissions")

    p_branch_pl = sub.add_parser("branch-pl", help="Branch-wise P&L")
    p_branch_pl.add_argument("--branch", default=None)
    p_branch_pl.add_argument("--from", dest="date_from", type=_parse_date)
    p_branch_pl.add_argument("--to", dest="date_to", type=_parse_date)

    p_branch_dash = sub.add_parser("branch-dashboard", help="Branch performance dashboard")
    p_branch_dash.add_argument("--from", dest="date_from", type=_parse_date)
    p_branch_dash.add_argument("--to", dest="date_to", type=_parse_date)

    p_icai = sub.add_parser("financial-statements", help="ICAI/Schedule III statements")
    p_icai.add_argument("--type", choices=["nce", "corporate"], default="nce")
    p_icai.add_argument("--from", dest="date_from", type=_parse_date)
    p_icai.add_argument("--to", dest="date_to", type=_parse_date)

    p_proj = sub.add_parser("construction-projects", help="Construction project report")
    p_proj.add_argument("--project", default=None)
    p_proj.add_argument("--as-on", dest="as_on", type=_parse_date)
    p_proj_create = sub.add_parser("construction-project-create", help="Create project")
    p_proj_create.add_argument("name")
    p_proj_create.add_argument("--customer", default=None)
    p_proj_create.add_argument("--location", default=None)
    p_proj_create.add_argument("--contract-value", type=float, default=0)

    p_amazon = sub.add_parser("amazon-sync", help="Sync Amazon seller data")
    p_amazon.add_argument("--from", dest="date_from", type=_parse_date)
    p_amazon.add_argument("--to", dest="date_to", type=_parse_date)
    p_amazon.add_argument("--marketplace", default="IN")
    sub.add_parser("amazon-marketplaces", help="List Amazon marketplaces")

    p_pos = sub.add_parser("pos-sync", help="Sync POS daily sales")
    p_pos.add_argument("--date", dest="sale_date", type=_parse_date)
    p_pos.add_argument("--provider", default=None)
    sub.add_parser("pos-providers", help="List supported POS providers")

    # Write-back commands (Tally CREATE)
    p_wv = sub.add_parser("write-voucher", help="Create a voucher in Tally")
    p_wv.add_argument("--type", required=True, help="Sales/Purchase/Receipt/Payment/Journal")
    p_wv.add_argument("--number", required=True, help="Voucher number")
    p_wv.add_argument("--date", dest="vdate", required=True, help="YYYY-MM-DD")
    p_wv.add_argument("--party", default=None)
    p_wv.add_argument("--narration", default="")
    p_wv.add_argument("--ledger", action="append", nargs=2, metavar=("NAME", "AMOUNT"),
                       required=True, help="Ledger name + signed amount (Dr=+, Cr=-)")
    p_wv.add_argument("--dry-run", action="store_true", help="Preview without writing")

    p_wvl = sub.add_parser("write-ledger", help="Create a ledger in Tally")
    p_wvl.add_argument("--name", required=True)
    p_wvl.add_argument("--parent", default="Sundry Debtors")
    p_wvl.add_argument("--opening", default="")
    p_wvl.add_argument("--dry-run", action="store_true")

    p_wsi = sub.add_parser("write-stock-item", help="Create a stock item in Tally")
    p_wsi.add_argument("--name", required=True)
    p_wsi.add_argument("--parent", default="Stock-in-Hand")
    p_wsi.add_argument("--uom", default="Nos")
    p_wsi.add_argument("--dry-run", action="store_true")

    p_cancel = sub.add_parser("cancel-voucher", help="Cancel/delete a voucher in Tally")
    p_cancel.add_argument("--type", required=True)
    p_cancel.add_argument("--number", required=True)
    p_cancel.add_argument("--dry-run", action="store_true")

    p_e2t = sub.add_parser("excel-to-tally", help="Import Excel vouchers directly into Tally")
    p_e2t.add_argument("file", help="Path to .xlsx file")
    p_e2t.add_argument("--dry-run", action="store_true")

    p_s2t = sub.add_parser("scan-to-tally", help="OCR scan a bill and create voucher in Tally")
    p_s2t.add_argument("file", help="Path to PDF/image bill")
    p_s2t.add_argument("--party", default=None, help="Override party name")
    p_s2t.add_argument("--dry-run", action="store_true")

    p_b2t = sub.add_parser("bank-to-tally", help="Import bank statement as Receipts in Tally")
    p_b2t.add_argument("file", help="Path to CSV/Excel bank statement")
    p_b2t.add_argument("--bank-ledger", default="Bank A/C")
    p_b2t.add_argument("--default-party", default="Sundry Debtors")
    p_b2t.add_argument("--dry-run", action="store_true")


    # Wave 9 - AI
    sub.add_parser("detect-duplicates", help="Detect suspected duplicate vouchers")
    sub.add_parser("detect-anomalies", help="Detect anomalous voucher amounts")

    # Wave 7 - Infrastructure
    sub.add_parser("webhooks-list", help="List registered webhooks")
    p_hook = sub.add_parser("webhooks-register", help="Register a webhook")
    p_hook.add_argument("--url", required=True)
    p_hook.add_argument("--event", required=True,
                        choices=["sync.completed", "sync.failed", "reconcile.issues_found",
                                 "license.activated", "license.expired", "voucher.imported"])
    p_hook.add_argument("--secret", default="")

    sub.add_parser("audit-log", help="Show recent audit log entries")
    sub.add_parser("plugins-list", help="List installed plugins")
    p_run_plug = sub.add_parser("plugin-run", help="Run a plugin")
    p_run_plug.add_argument("name")
    p_run_plug.add_argument("args", nargs="*")

    # Wave 8 - Utilities
    p_backup = sub.add_parser("backup", help="Backup SQLite DB")
    p_backup.add_argument("--output", default=None)
    p_backup.add_argument("--keep", type=int, default=7)
    p_backup.add_argument("--no-compress", action="store_true")
    p_restore = sub.add_parser("restore", help="Restore from backup")
    p_restore.add_argument("backup_file")

    # Tier 2.7 - Excel export
    p_xl = sub.add_parser("export-excel", help="Export a report to .xlsx")
    p_xl.add_argument("report_type",
                      choices=["trial_balance", "profit_loss", "balance_sheet",
                               "day_book", "ledger_statement", "aging",
                               "gstr1", "gstr3b", "gst_summary", "reconciliation",
                               "purchase_analysis"])
    p_xl.add_argument("--out", required=True, help="Output file path (.xlsx)")
    p_xl.add_argument("--from", dest="date_from", type=_parse_date)
    p_xl.add_argument("--to", dest="date_to", type=_parse_date)
    p_xl.add_argument("--as-on", dest="as_on", type=_parse_date)
    p_xl.add_argument("--ledger", dest="ledger_name", help="For ledger_statement")
    p_xl.add_argument("--party-type", dest="party_type",
                      choices=["debtors", "creditors", "both"], default="both")
    p_xl.add_argument("--fy", help="Financial year for purchase_analysis (e.g. 2025-26)")
    p_xl.add_argument("--supplier", help="Filter purchase_analysis by supplier")
    p_xl.add_argument("--item", help="Filter purchase_analysis by item")

    # Tier 1.1 - sync history
    sub.add_parser("sync-history", help="Show recent sync runs")
    sub.add_parser("data-freshness", help="Show data freshness summary")

    # Wave 1 - Licensing
    p_act = sub.add_parser("activate-license", help="Activate a license file")
    p_act.add_argument("license_file", help="Path to .lic file")
    sub.add_parser("license-info", help="Show current license/tier info")
    sub.add_parser("license-features", help="List enabled features for current tier")
    sub.add_parser("start-trial", help="Start 14-day Pro trial (one per installation)")
    sub.add_parser("deactivate-license", help="Remove license, revert to free tier")

    # Phase 5 - server
    sub.add_parser("runserver", help="Run Django web server")
    sub.add_parser("run-scheduler", help="Run background scheduler")
    p_sync = sub.add_parser("schedule-sync", help="Schedule periodic master sync")
    p_sync.add_argument("--every", type=int, default=3600, help="seconds")

    return parser


def dispatch(args):
    cmd = args.command

    if cmd == "sync-companies":
        from storage.company_registry import sync_companies
        companies = sync_companies()
        print(f"Synced {len(companies)} companies.")
        return

    if cmd == "list-companies":
        from storage.company_registry import list_companies
        for c in list_companies():
            print(f"  [{c['id']}] {c['name']}  (last seen: {c['last_seen_at']})")
        return

    if cmd == "select-company":
        from storage.company_registry import select_company
        company = select_company(args.company_id)
        print(f"Selected: [{company['id']}] {company['name']}")
        return

    if cmd == "show-context":
        from core.company_context import get_current_company
        company = get_current_company()
        print(f"Current company: [{company['id']}] {company['name']}")
        return

    # Phase 2
    master_readers = {
        "read-ledgers": ("modules.ledger_reader", "read_ledgers"),
        "read-groups": ("modules.group_reader", "read_groups"),
        "read-voucher-types": ("modules.voucher_type_reader", "read_voucher_types"),
        "read-stock-groups": ("modules.stock_group_reader", "read_stock_groups"),
        "read-stock-items": ("modules.stock_item_reader", "read_stock_items"),
        "read-uom": ("modules.uom_reader", "read_uoms"),
        "read-cost-centres": ("modules.cost_centre_reader", "read_cost_centres"),
        "read-cost-categories": ("modules.cost_category_reader", "read_cost_categories"),
        "read-godowns": ("modules.godown_reader", "read_godowns"),
    }

    if cmd in master_readers:
        mod_path, fn_name = master_readers[cmd]
        import importlib
        module = importlib.import_module(mod_path)
        result = getattr(module, fn_name)()
        print(f"Done. Records: {len(result) if result else 0}")
        return

    if cmd == "read-all-masters":
        from services.sync_service import sync_all_masters
        result = sync_all_masters(triggered_by="cli")
        print(f"Masters synced. Total records: {result['total_records']}")
        if result['errors']:
            print(f"Errors ({len(result['errors'])}):")
            for e in result['errors']:
                print(f"  - {e}")
        return

    # Phase 3
    if cmd == "read-vouchers":
        from services.sync_service import sync_vouchers
        result = sync_vouchers(
            date_from=args.date_from,
            date_to=args.date_to,
            voucher_type=args.voucher_type,
            triggered_by="cli",
        )
        print(f"Vouchers read: {result['vouchers_read']} ({result['from']} -> {result['to']})")
        return

    if cmd == "read-all-vouchers":
        from modules.transactions.voucher_reader import read_current_fy_vouchers
        result = read_current_fy_vouchers()
        print(f"Vouchers read: {len(result)}")
        return

    # Phase 4
    if cmd == "trial-balance":
        from reports.trial_balance import generate_trial_balance
        tb = generate_trial_balance(args.date_from, args.date_to)
        print(f"Trial balance rows: {len(tb['rows'])}")
        print(f"Total debit : {tb['total_debit']}")
        print(f"Total credit: {tb['total_credit']}")
        return

    if cmd == "profit-loss":
        from reports.profit_loss import generate_profit_loss
        pl = generate_profit_loss(args.date_from, args.date_to)
        print(f"Revenue total : {pl['revenue_total']}")
        print(f"Expense total : {pl['expense_total']}")
        print(f"Net profit    : {pl['net_profit']}")
        return

    if cmd == "balance-sheet":
        from reports.balance_sheet import generate_balance_sheet
        bs = generate_balance_sheet(args.as_on)
        print(f"Assets total : {bs['assets_total']}")
        print(f"Liabilities  : {bs['liabilities_total']}")
        print(f"Difference   : {bs['difference']}")
        return

    if cmd == "day-book":
        from reports.day_book import generate_day_book
        rows = generate_day_book(args.date_from, args.date_to)
        print(f"Day book rows: {len(rows)}")
        return

    if cmd == "ledger-statement":
        from reports.ledger_statement import generate_ledger_statement
        stmt = generate_ledger_statement(args.ledger_name, args.date_from, args.date_to)
        print(f"Opening : {stmt['opening']}")
        print(f"Closing : {stmt['closing']}")
        print(f"Entries : {len(stmt['entries'])}")
        return

    if cmd == "gst-summary":
        from services.report_service import gst_summary
        result = gst_summary(args.date_from if hasattr(args, 'date_from') else None,
                             args.date_to if hasattr(args, 'date_to') else None)
        print(result)
        return

    if cmd == "aging":
        from services.report_service import aging_report
        result = aging_report(as_on=args.as_on, party_type=args.party_type)
        for pt in ("debtors", "creditors"):
            if result.get(pt):
                print(f"\n=== {pt.upper()} ===")
                print(f"Grand total: {result[pt]['grand_total']}")
                for bucket, total in result[pt]['bucket_totals'].items():
                    print(f"  {bucket}: {total}")
        return

    if cmd == "gstr1":
        from services.report_service import gstr1
        result = gstr1(args.date_from, args.date_to)
        print(f"GSTR-1 sections:")
        for section, totals in result['section_totals'].items():
            print(f"  {section}: {totals['count']} invoices, taxable={totals['taxable_value']}")
        print(f"Grand total taxable: {result['grand_total']['taxable_value']}")
        return

    if cmd == "gstr3b":
        from services.report_service import gstr3b
        result = gstr3b(args.date_from, args.date_to)
        print(f"Output tax : {result['section_3_1_outward_supplies']['total_tax']}")
        print(f"ITC        : {result['section_3_2_itc']['igst'] + result['section_3_2_itc']['cgst'] + result['section_3_2_itc']['sgst'] + result['section_3_2_itc']['cess']}")
        print(f"Net payable: {result['net_tax_payable']}")
        return

    # Tier 2.7 - Excel export
    if cmd == "export-excel":
        from services.report_service import export_excel
        params = {
            "date_from_obj": getattr(args, 'date_from', None),
            "date_to_obj": getattr(args, 'date_to', None),
            "as_on_obj": getattr(args, 'as_on', None),
            "ledger_name": getattr(args, 'ledger_name', None),
            "party_type": getattr(args, 'party_type', 'both'),
            "fy": getattr(args, 'fy', None),
            "supplier": getattr(args, 'supplier', None),
            "item": getattr(args, 'item', None),
        }
        data = export_excel(args.report_type, params)
        with open(args.out, "wb") as f:
            f.write(data)
        print(f"Excel exported: {args.out} ({len(data)} bytes)")
        return

    if cmd == "sync-history":
        from services.sync_service import get_sync_history
        runs = get_sync_history(limit=20)
        print(f"Recent {len(runs)} sync runs:")
        for r in runs:
            print(f"  #{r['id']} [{r['status']}] {r['sync_type']}/{r['reader_name']} "
                  f"company={r['company_name']} read={r['records_read']} "
                  f"persisted={r['records_persisted']} errors={r['errors_count']} "
                  f"at={r['started_at']}")
        return

    if cmd == "data-freshness":
        from services.sync_service import get_data_freshness
        info = get_data_freshness()
        if not info:
            print("No company selected.")
            return
        print(f"Company: {info['company_name']}")
        print(f"Last master sync : {info['last_master_sync_at'] or 'never'}")
        print(f"Last voucher sync: {info['last_voucher_sync_at'] or 'never'}")
        return

    # Wave 1 - Licensing
    if cmd == "activate-license":
        from core.licensing import activate_license
        from core.exceptions import LicenseError
        try:
            lic = activate_license(args.license_file)
            print("=" * 60)
            print("LICENSE ACTIVATED")
            print("=" * 60)
            print(f"  Customer : {lic.customer_name}")
            print(f"  Email    : {lic.customer_email}")
            print(f"  Tier     : {lic.tier}")
            print(f"  License ID: {lic.license_id}")
            print(f"  Issued   : {lic.issued_at.isoformat()}")
            print(f"  Expires  : {lic.expiry.isoformat()}")
            print(f"  Days left: {lic.days_until_expiry()}")
            if lic.is_in_grace_period():
                print(f"  Status   : IN GRACE PERIOD (expires soon)")
            print()
            print(f"  Features enabled: {len(lic.features)}")
        except LicenseError as exc:
            print(f"\nERROR activating license: {exc}")
            sys.exit(1)
        return

    if cmd == "license-info":
        from core.licensing import get_active_license
        from core.feature_flags import current_tier
        from core.tier_config import (
            TIER_LIMITS, TRIAL_DURATION_DAYS, LICENSE_GRACE_PERIOD_DAYS,
        )
        from storage.license_state import (
            get_trial_started_at, get_machine_fingerprint,
        )
        from datetime import datetime, timezone, timedelta

        tier = current_tier()
        lic = get_active_license()
        trial_started = get_trial_started_at()

        print("=" * 60)
        print("LICENSE STATUS")
        print("=" * 60)
        print(f"  Current tier          : {tier}")
        print(f"  Machine fingerprint   : {get_machine_fingerprint()[:16]}...")

        if lic:
            print(f"  License ID            : {lic.license_id}")
            print(f"  Customer              : {lic.customer_name}")
            print(f"  Email                 : {lic.customer_email}")
            print(f"  Tier                  : {lic.tier}")
            print(f"  Issued                : {lic.issued_at.isoformat()}")
            print(f"  Expires               : {lic.expiry.isoformat()}")
            print(f"  Days until expiry     : {lic.days_until_expiry()}")
            if lic.is_in_grace_period():
                print(f"  Status                : IN GRACE PERIOD")
            print(f"  Max companies         : {lic.max_companies}")
            print(f"  Max users             : {lic.max_users}")
        elif trial_started:
            from core.licensing import _parse_iso
            try:
                started = _parse_iso(trial_started)
                end = started + timedelta(days=TRIAL_DURATION_DAYS)
                now = datetime.now(timezone.utc)
                days_left = max(0, (end - now).days)
                print(f"  Trial started         : {started.isoformat()}")
                print(f"  Trial expires         : {end.isoformat()}")
                print(f"  Trial days left       : {days_left}")
            except Exception:
                print(f"  Trial started         : {trial_started}")
        else:
            print(f"  No license active.")
            print(f"  Trial available       : YES (14 days, Pro tier)")
            print(f"  Run                   : python main.py start-trial")

        limits = TIER_LIMITS.get(tier, TIER_LIMITS["free"])
        print(f"  Voucher history days  : {limits.get('voucher_history_days') or 'unlimited'}")
        print(f"  Max sync runs/day     : {limits.get('max_sync_runs_per_day') or 'unlimited'}")
        print(f"  Grace period          : {LICENSE_GRACE_PERIOD_DAYS} days")
        return

    if cmd == "license-features":
        from core.feature_flags import current_tier, is_enabled
        from core.tier_config import features_for_tier, TIER_ORDER

        tier = current_tier()
        features = sorted(features_for_tier(tier))
        print(f"Tier: {tier}")
        print(f"Enabled features ({len(features)}):")
        for f in features:
            status = "ENABLED" if is_enabled(f) else "—"
            print(f"  [{status}] {f}")
        return

    if cmd == "start-trial":
        from storage.license_state import start_trial
        from core.exceptions import TrialAlreadyUsedError
        from datetime import datetime, timezone, timedelta
        from core.tier_config import TRIAL_DURATION_DAYS

        try:
            ts = start_trial()
            started = datetime.fromisoformat(ts)
            end = started + timedelta(days=TRIAL_DURATION_DAYS)
            print("=" * 60)
            print("TRIAL STARTED")
            print("=" * 60)
            print(f"  Tier granted  : trial (= Pro features)")
            print(f"  Duration      : {TRIAL_DURATION_DAYS} days")
            print(f"  Started       : {started.isoformat()}")
            print(f"  Expires       : {end.isoformat()}")
            print()
            print("  You now have access to all Pro tier features.")
            print("  To unlock Business/Enterprise features, purchase a license.")
        except TrialAlreadyUsedError as exc:
            print(f"\nERROR: {exc}")
            sys.exit(1)
        return

    if cmd == "deactivate-license":
        from core.licensing import deactivate_license
        deactivate_license()
        print("License deactivated. Reverted to free tier.")
        return

    if cmd == "reconcile":
        from reports.reconciliation import run_full_reconciliation
        result = run_full_reconciliation()
        for section, items in result.items():
            print(f"\n{section}:")
            for item in items:
                print(f"  - {item}")
        return

    # Wave 2/3 - new reports
    if cmd == "stock-ageing":
        from core.feature_flags import check_feature
        check_feature("stock_ageing")
        from reports.stock_ageing import generate_stock_ageing
        result = generate_stock_ageing(args.as_on)
        print(f"Stock ageing: {len(result['rows'])} items")
        for bucket, totals in result["bucket_totals"].items():
            print(f"  {bucket}: qty={totals['qty']}, value={totals['value']}")
        return

    if cmd == "compliance-calendar":
        from core.feature_flags import check_feature
        check_feature("compliance_calendar")
        from reports.compliance_calendar import generate_compliance_calendar
        result = generate_compliance_calendar(days_ahead=args.days_ahead)
        print(f"Upcoming compliances ({result['total_upcoming']}):")
        print(f"  Overdue: {result['summary']['overdue']}")
        print(f"  Critical (<=7 days): {result['summary']['critical']}")
        print(f"  Upcoming (<=30 days): {result['summary']['upcoming']}")
        for item in result["items"][:10]:
            print(f"  [{item['urgency']}] {item['due_date']} - {item['label']}")
        return

    if cmd == "cost-centre-pl":
        from core.feature_flags import check_feature
        check_feature("cost_centre_pl")
        from reports.cost_centre_pl import generate_cost_centre_pl
        result = generate_cost_centre_pl(args.date_from, args.date_to)
        print(f"Cost centres: {result['total_cost_centres']}")
        for cc in result["cost_centres"][:5]:
            print(f"  {cc['cost_centre']}: income={cc['income_total']}, "
                  f"expense={cc['expense_total']}, net={cc['net_profit']}")
        return

    if cmd == "cash-flow":
        from core.feature_flags import check_feature
        check_feature("cash_flow_statement")
        from reports.cash_flow import generate_cash_flow
        result = generate_cash_flow(args.date_from, args.date_to)
        print(f"Cash Flow Statement ({result['method']} method)")
        print(f"  Net profit: {result['operating_activities']['net_profit']}")
        print(f"  Working capital: {result['operating_activities']['total_working_capital']}")
        print(f"  Investing: {result['investing_total']}")
        print(f"  Financing: {result['financing_total']}")
        print(f"  Net cash change (calculated): {result['net_cash_change_calculated']}")
        print(f"  Net cash change (actual): {result['net_cash_change_actual']}")
        return

    if cmd == "comparative-pl":
        from core.feature_flags import check_feature
        check_feature("comparative_reports")
        from reports.comparative import generate_comparative_pl
        result = generate_comparative_pl(
            args.p1_from, args.p1_to, args.p2_from, args.p2_to,
        )
        print(f"Comparative P&L")
        print(f"  Income:    P1={result['totals']['income']['period1']} -> "
              f"P2={result['totals']['income']['period2']} "
              f"(change {result['totals']['income']['change']})")
        print(f"  Expenses:  P1={result['totals']['expenses']['period1']} -> "
              f"P2={result['totals']['expenses']['period2']} "
              f"(change {result['totals']['expenses']['change']})")
        print(f"  Net profit: P1={result['totals']['net_profit']['period1']} -> "
              f"P2={result['totals']['net_profit']['period2']} "
              f"(change {result['totals']['net_profit']['change']})")
        return

    if cmd == "budget-variance":
        from core.feature_flags import check_feature
        check_feature("budget_variance")
        from reports.budget_variance import generate_budget_variance
        result = generate_budget_variance(args.fy, args.month)
        print(f"Budget vs Actual for {result['month_label']}")
        print(f"  Total budget: {result['totals']['budget']}")
        print(f"  Total actual: {result['totals']['actual']}")
        print(f"  Variance: {result['totals']['variance']}")
        for r in result["rows"][:10]:
            print(f"  {r['ledger']}: budget={r['budget']} actual={r['actual']} "
                  f"var={r['variance']} ({r['variance_pct']}%)")
        return

    if cmd == "purchase-analysis":
        from core.feature_flags import check_feature
        check_feature("report_purchase_analysis")
        from services.report_service import purchase_analysis
        result = purchase_analysis(
            financial_year=args.fy,
            supplier=args.supplier,
            item=args.item,
        )

        print("=" * 60)
        print(f"PURCHASE ANALYSIS - FY {result['financial_year']}")
        print("=" * 60)
        s = result["summary"]
        print(f"  Total purchase value : ₹{s['total_purchase_value']:,.2f}")
        print(f"  Total returns        : ₹{s['total_return_value']:,.2f}")
        print(f"  Net purchase value   : ₹{s['net_purchase_value']:,.2f}")
        print(f"  Total quantity       : {s['total_qty']:,.3f}")
        print(f"  Unique suppliers     : {s['unique_suppliers']}")
        print(f"  Unique items         : {s['unique_items']}")
        print(f"  Total vouchers       : {s['total_vouchers']}")
        if result["filters"]["supplier"]:
            print(f"  Filter (supplier)    : {result['filters']['supplier']}")
        if result["filters"]["item"]:
            print(f"  Filter (item)        : {result['filters']['item']}")

        print(f"\n--- Monthly Breakdown ({len(result['monthly_breakdown'])} months) ---")
        print(f"  {'Month':<12} {'Purchase':>15} {'Returns':>12} {'Net':>15} {'Vch':>5}")
        for m in result["monthly_breakdown"]:
            print(f"  {m['month']:<12} ₹{m['purchase_value']:>13,.2f} "
                  f"₹{m['return_value']:>10,.2f} ₹{m['net_value']:>13,.2f} "
                  f"{m['voucher_count']:>5}")

        print(f"\n--- Top 10 Suppliers ---")
        for s in result["supplier_breakdown"][:10]:
            print(f"  {s['supplier'][:35]:<35} ₹{s['total_value']:>12,.2f}  "
                  f"{s['voucher_count']:>3} vch  {s['items_supplied_count']:>3} items")

        print(f"\n--- Top 10 Items ---")
        for i in result["item_breakdown"][:10]:
            avg = f"₹{i['avg_rate']:,.2f}" if i['avg_rate'] else "-"
            print(f"  {i['item'][:30]:<30} qty={i['total_qty']:>10,.3f}  "
                  f"₹{i['total_value']:>12,.2f}  avg={avg}")

        print(f"\n--- Price Trends ({len(result['price_trends'])} items) ---")
        for pt in result["price_trends"][:10]:
            direction = pt["trend_direction"]
            change = f"{pt['change_pct']:+.1f}%" if pt['change_pct'] is not None else "-"
            print(f"  {pt['item'][:30]:<30} ₹{pt['first_rate']:>8,.2f} -> "
                  f"₹{pt['last_rate']:>8,.2f}  ({change}, {direction})")

        print(f"\n--- Item × Supplier Matrix (top 10) ---")
        for m in result["item_supplier_matrix"][:10]:
            print(f"  {m['item'][:25]:<25} <- {m['supplier'][:25]:<25} "
                  f"qty={m['qty']:>8,.3f} ₹{m['value']:>10,.2f}")

        if result["non_inventory_purchases"]:
            print(f"\n--- Non-inventory purchases (services, expenses): "
                  f"{len(result['non_inventory_purchases'])} vouchers ---")
            for n in result["non_inventory_purchases"][:5]:
                print(f"  {n['voucher_date']} #{n['voucher_number']} "
                      f"{n['supplier'][:25]:<25} ₹{n['amount']:>10,.2f}")

        print(f"\nReport snapshot saved to DB.")
        return

    # Tier A - Quick wins dispatch
    if cmd == "cheque-banks":
        from reports.cheque_printing import list_supported_banks
        banks = list_supported_banks()
        print("Supported bank cheque layouts:")
        for b in banks:
            print(f"  {b['code']:<10} - {b['name']}")
        return

    if cmd == "cheque-print":
        from core.feature_flags import check_feature
        check_feature("cheque_printing")
        from pathlib import Path as _P
        from reports.cheque_printing import generate_cheque_pdf
        out = _P(args.out) if args.out else None
        path = generate_cheque_pdf(args.voucher_id, bank=args.bank, output_path=out)
        print(f"Cheque PDF generated: {path}")
        return

    if cmd == "barcodes":
        from core.feature_flags import check_feature
        check_feature("barcode_printing")
        from pathlib import Path as _P
        from reports.barcode_printing import (
            generate_barcodes_pdf, generate_single_barcode,
        )
        if args.single:
            out = _P(args.out) if args.out else None
            path = generate_single_barcode(args.single, args.type, out)
            print(f"Single barcode generated: {path}")
        else:
            out = _P(args.out) if args.out else None
            path = generate_barcodes_pdf(
                barcode_type=args.type, output_path=out,
            )
            print(f"Barcode PDF generated: {path}")
        return

    if cmd == "price-list":
        from core.feature_flags import check_feature
        check_feature("item_price_list")
        from reports.price_list import generate_price_list
        result = generate_price_list(
            category=args.category,
            include_gst=not args.no_gst,
        )
        print(f"Price List ({result['total_items']} items):")
        print(f"  Total stock value: ₹{result['summary']['total_stock_value']:,.2f}")
        print(f"  Categories:        {result['summary']['categories']}")
        print(f"\n  {'Item':<25} {'UOM':<8} {'GST':<5} {'Rate':>10} {'Incl GST':>10}")
        for i in result["items"][:15]:
            incl = f"₹{i['rate_incl_gst']:,.2f}" if i.get("rate_incl_gst") else "-"
            print(f"  {i['item'][:25]:<25} {i['uom'] or '-':<8} "
                  f"{i['gst_rate'] or 0:<5} ₹{i['rate_excl_gst']:>9,.2f} {incl:>10}")
        return

    if cmd == "godown-transfers":
        from core.feature_flags import check_feature
        check_feature("godown_transfer_reports")
        from reports.godown_transfers import generate_godown_transfers
        result = generate_godown_transfers(args.date_from, args.date_to)
        s = result["summary"]
        print(f"Godown Transfers ({s['total_transfers']} transfers, "
              f"{s['godowns_involved']} godowns)")
        print(f"Total qty moved: {s['total_qty_moved']}")
        print(f"\n--- By Godown ---")
        for g in result["by_godown"]:
            print(f"  {g['godown']:<25} in={g['in_qty']:>8} out={g['out_qty']:>8} "
                  f"net={g['net_qty']:>8} vch={g['voucher_count']}")
        print(f"\n--- Top 5 Items ---")
        for i in result["by_item"][:5]:
            print(f"  {i['item'][:30]:<30} qty={i['qty']:>8} ({i['count']} transfers)")
        return

    if cmd == "godown-stock":
        from core.feature_flags import check_feature
        check_feature("godown_stock_summary")
        from reports.godown_stock_summary import generate_godown_stock_summary
        result = generate_godown_stock_summary(args.as_on)
        s = result["summary"]
        print(f"Godown Stock Summary as on {result['as_on']}")
        print(f"  Godowns:       {s['total_godowns']}")
        print(f"  Items:         {s['total_items']}")
        print(f"  Total qty:     {s['total_qty']}")
        print(f"  Total value:   ₹{s['total_value']:,.2f}")
        print(f"\n--- By Godown ---")
        for g in result["godowns"]:
            print(f"  {g['godown']:<25} items={g['items']:>4} "
                  f"qty={g['total_qty']:>8} value=₹{g['total_value']:>12,.2f}")
        return

    if cmd == "validate-gstin":
        from core.gstin_validator import validate_gstin
        result = validate_gstin(args.gstin)
        if result["valid"]:
            print(f"✓ VALID GSTIN: {result['gstin']}")
            d = result["details"]
            print(f"  State:        {d.get('state_name', '-')}")
            print(f"  PAN:          {d.get('pan', '-')}")
            print(f"  Entity type:  {d.get('entity_type', '-')}")
            print(f"  Checksum:     {d.get('checksum_provided', '-')} ✓")
        else:
            print(f"✗ INVALID GSTIN: {result['gstin']}")
            for err in result["errors"]:
                print(f"  - {err}")
        return

    if cmd == "validate-gstin-batch":
        from core.gstin_validator import validate_gstin_batch
        results = validate_gstin_batch(args.gstin_list)
        valid = sum(1 for r in results if r["valid"])
        print(f"Validated {len(results)} GSTINs: {valid} valid, "
              f"{len(results) - valid} invalid")
        for r in results:
            mark = "✓" if r["valid"] else "✗"
            print(f"  {mark} {r['gstin']}")
            if not r["valid"]:
                for err in r["errors"][:2]:
                    print(f"      - {err}")
        return

    if cmd == "ratio-analysis":
        from core.feature_flags import check_feature
        check_feature("ratio_analysis")
        from reports.ratio_analysis import generate_ratio_analysis
        result = generate_ratio_analysis(
            as_on=args.as_on,
            period_from=args.date_from,
            period_to=args.date_to,
        )
        print("=" * 60)
        print(f"FINANCIAL RATIO ANALYSIS")
        print("=" * 60)
        sd = result["source_data"]
        print(f"  As on:           {result['as_on']}")
        print(f"  Period:          {result['period_from']} to {result['period_to']}")
        print(f"  Total assets:    ₹{sd['total_assets']:,.2f}")
        print(f"  Total liabilities: ₹{sd['total_liabilities']:,.2f}")
        print(f"  Total equity:    ₹{sd['total_equity']:,.2f}")
        print(f"  Revenue:         ₹{sd['revenue']:,.2f}")
        print(f"  Net profit:      ₹{sd['net_profit']:,.2f}")

        l = result["liquidity_ratios"]
        print(f"\n--- Liquidity Ratios ---")
        print(f"  Current ratio:  {l['current_ratio']}")
        print(f"  Quick ratio:    {l['quick_ratio']}")

        lv = result["leverage_ratios"]
        print(f"\n--- Leverage Ratios ---")
        print(f"  Debt-Equity:    {lv['debt_equity']}")
        print(f"  Debt ratio:     {lv['debt_ratio']}")

        p = result["profitability_ratios"]
        print(f"\n--- Profitability Ratios ---")
        print(f"  Gross margin:   {p['gross_margin_pct']}%")
        print(f"  Net margin:     {p['net_margin_pct']}%")
        print(f"  ROE:            {p['return_on_equity_pct']}%")

        a = result["activity_ratios"]
        print(f"\n--- Activity Ratios ---")
        print(f"  Inventory turnover: {a['inventory_turnover']}x")
        print(f"  Debtor days:        {a['debtor_days']} days")
        print(f"  Creditor days:      {a['creditor_days']} days")
        return

    if cmd == "mis-dashboard":
        from core.feature_flags import check_feature
        check_feature("mis_dashboard")
        from reports.mis_dashboard import generate_mis_dashboard
        result = generate_mis_dashboard()
        k = result["kpis"]
        print("=" * 60)
        print(f"MIS DASHBOARD — As on {result['as_on']}")
        print("=" * 60)
        print(f"  Revenue MTD:      ₹{k['revenue_mtd']:,.2f}")
        print(f"  Revenue YTD:      ₹{k['revenue_ytd']:,.2f}")
        print(f"  Expenses MTD:     ₹{k['expenses_mtd']:,.2f}")
        print(f"  Expenses YTD:     ₹{k['expenses_ytd']:,.2f}")
        print(f"  Net profit MTD:   ₹{k['net_profit_mtd']:,.2f} "
              f"(margin {k['net_margin_mtd_pct']}%)")
        print(f"  Net profit YTD:   ₹{k['net_profit_ytd']:,.2f} "
              f"(margin {k['net_margin_ytd_pct']}%)")
        print(f"  Debtors:          ₹{k['debtors_outstanding']:,.2f}")
        print(f"  Creditors:        ₹{k['creditors_outstanding']:,.2f}")
        print(f"  Cash + Bank:      ₹{k['cash_bank_balance']:,.2f}")

        print(f"\n--- Top 5 Customers ---")
        for c in result["top_5_customers"]:
            print(f"  {c['customer'][:30]:<30} ₹{c['total_sales']:>12,.2f}")

        print(f"\n--- Top 5 Items Sold ---")
        for i in result["top_5_items_sold"]:
            print(f"  {i['item'][:25]:<25} qty={i['qty']:>6} ₹{i['value']:>10,.2f}")

        print(f"\n--- Top 5 Suppliers ---")
        for s in result["top_5_suppliers"]:
            print(f"  {s['supplier'][:30]:<30} ₹{s['total_purchases']:>12,.2f}")

        if result["alerts"]:
            print(f"\n--- Alerts ({len(result['alerts'])}) ---")
            for a in result["alerts"]:
                print(f"  [{a['level'].upper()}] {a['type']}: {a['message']}")
        return

    if cmd == "voucher-lock":
        from core.feature_flags import check_feature
        check_feature("voucher_locking")
        from core.voucher_locking import lock_voucher
        if lock_voucher(args.voucher_id, locked_by=args.by):
            print(f"Voucher {args.voucher_id} locked.")
        else:
            print(f"Voucher {args.voucher_id} was already locked.")
        return

    if cmd == "voucher-unlock":
        from core.feature_flags import check_feature
        check_feature("voucher_locking")
        from core.voucher_locking import unlock_voucher
        if unlock_voucher(args.voucher_id):
            print(f"Voucher {args.voucher_id} unlocked.")
        else:
            print(f"Voucher {args.voucher_id} was not locked.")
        return

    if cmd == "voucher-locked":
        from core.feature_flags import check_feature
        check_feature("voucher_locking")
        from core.voucher_locking import list_locked_vouchers
        rows = list_locked_vouchers()
        print(f"Locked vouchers ({len(rows)}):")
        for r in rows:
            print(f"  #{r['id']} {r['voucher_type']} #{r['voucher_number']} "
                  f"date={r['voucher_date']} amount={r['amount']} "
                  f"locked_at={r['locked_at']} by={r['locked_by']}")
        return

    if cmd == "voucher-lock-period":
        from core.feature_flags import check_feature
        check_feature("voucher_locking")
        from core.voucher_locking import lock_period
        from core.company_context import get_current_company_id
        date_to_str = args.date_to.strftime("%Y%m%d")
        result = lock_period(get_current_company_id(), date_to_str, args.by)
        print(f"Period locked: {result['vouchers_locked']} vouchers "
              f"locked up to {result['locked_until']}")
        return

    if cmd == "import-template":
        from modules.imports.excel_voucher_import import generate_template
        path = generate_template()
        print(f"Template generated: {path}")
        print("Fill the template and run:")
        print(f"  python main.py import-excel {path}")
        return

    if cmd == "import-excel":
        from core.feature_flags import check_feature
        check_feature("excel_bulk_import")
        from modules.imports.excel_voucher_import import import_vouchers_from_excel
        write_to_tally = getattr(args, 'write_to_tally', False)
        confirm = not getattr(args, 'no_confirm', False)
        if write_to_tally:
            check_feature("tally_writeback")
        result = import_vouchers_from_excel(
            args.file,
            dry_run=args.dry_run,
            write_to_tally=write_to_tally,
            confirm_tally_write=confirm,
        )
        print(f"Excel import {'(dry run)' if args.dry_run else ''}:")
        print(f"  Total rows:   {result['total_rows']}")
        print(f"  Imported:     {result['imported']}")
        print(f"  Skipped:      {result['skipped']}")
        print(f"  Errors:       {len(result['errors'])}")
        if result.get("tally_write_results"):
            tw = result["tally_write_results"]
            print(f"\n  Tally Write Results:")
            print(f"    Created: {tw.get('created', 0)}")
            print(f"    Failed:  {tw.get('failed', 0)}")
        return

    if cmd == "import-xml":
        from core.feature_flags import check_feature
        check_feature("tally_xml_import")
        from modules.imports.tally_xml_import import import_vouchers_auto
        write_to_tally = getattr(args, 'write_to_tally', False)
        if write_to_tally:
            check_feature("tally_writeback")
        result = import_vouchers_auto(args.file, dry_run=args.dry_run)
        print(f"Import {'(dry run)' if args.dry_run else ''}:")
        print(f"  File:          {result['file']}")
        print(f"  Format:        {result['format']}")
        print(f"  Vouchers found: {result['vouchers_found']}")
        print(f"  Imported:      {result['imported']}")
        return

    # Tally Write-Back dispatch
    if cmd == "tally-write":
        from core.feature_flags import check_feature
        check_feature("tally_writeback")
        from core.tally_writer import (
            build_sales_voucher, build_purchase_voucher,
            build_receipt_voucher, build_payment_voucher,
            build_journal_voucher, create_voucher,
        )

        vdate = args.date.replace("-", "")
        confirm = not args.no_confirm

        builders = {
            "Sales": lambda: build_sales_voucher(
                args.number, vdate, args.party, args.amount,
                sales_ledger=args.sales_ledger, narration=args.narration,
            ),
            "Purchase": lambda: build_purchase_voucher(
                args.number, vdate, args.party, args.amount,
                purchase_ledger=args.purchase_ledger, narration=args.narration,
            ),
            "Receipt": lambda: build_receipt_voucher(
                args.number, vdate, args.party, args.amount,
                bank_ledger=args.bank_ledger, narration=args.narration,
            ),
            "Payment": lambda: build_payment_voucher(
                args.number, vdate, args.party, args.amount,
                bank_ledger=args.bank_ledger, narration=args.narration,
            ),
            "Journal": lambda: build_journal_voucher(
                args.number, vdate, args.debit_ledger, args.credit_ledger,
                args.amount, narration=args.narration,
            ),
        }

        voucher = builders[args.type]()
        result = create_voucher(voucher, dry_run=args.dry_run, confirm=confirm)
        if result["success"]:
            print(f"\n✓ {'Dry run: ' if args.dry_run else ''}Voucher would be{' ' if args.dry_run else ' '}created:")
            print(f"  Type:   {args.type}")
            print(f"  Number: {args.number}")
            print(f"  Date:   {args.date}")
            print(f"  Amount: ₹{args.amount:,.2f}")
            if args.dry_run and result.get("xml_preview"):
                print(f"\n  XML Preview (first 500 chars):")
                print(f"  {result['xml_preview']}")
        else:
            print(f"\n✗ Failed: {result['message']}")
            if result.get("validation_errors"):
                for err in result["validation_errors"]:
                    print(f"  - {err}")
        return

    if cmd == "recurring-run":
        from core.feature_flags import check_feature
        check_feature("tally_writeback")
        from modules.transactions.recurring_vouchers import run_due_templates
        result = run_due_templates(write_to_tally=True, confirm=True)
        print(f"Recurring Vouchers Run:")
        print(f"  Templates checked: {result['templates_checked']}")
        print(f"  Vouchers generated: {result['vouchers_generated']}")
        for r in result.get("results", []):
            mark = "✓" if r.get("success") else "✗"
            print(f"  {mark} {r['template']}: ₹{r['amount']:,.2f}")
        return

    if cmd == "recurring-create":
        from core.feature_flags import check_feature
        check_feature("tally_writeback")
        from modules.transactions.recurring_vouchers import create_template
        from core.company_context import get_current_company_id
        tid = create_template(
            company_id=get_current_company_id(),
            template_name=args.name,
            voucher_type=args.type,
            amount=args.amount,
            debit_ledger=args.debit_ledger,
            credit_ledger=args.credit_ledger,
            frequency=args.frequency,
            day_of_month=args.day,
            narration=args.narration,
        )
        print(f"Recurring template created: ID={tid}, name='{args.name}'")
        print(f"  Type: {args.type}, Amount: ₹{args.amount:,.2f}")
        print(f"  Frequency: {args.frequency}, Day: {args.day}")
        return

    if cmd == "recurring-list":
        from core.feature_flags import check_feature
        check_feature("tally_writeback")
        from modules.transactions.recurring_vouchers import list_templates
        templates = list_templates()
        print(f"Recurring Voucher Templates ({len(templates)}):")
        for t in templates:
            print(f"  #{t['id']} {t['template_name']}: {t['voucher_type']} "
                  f"₹{t['amount']:,.2f} {t['frequency']} "
                  f"Dr:{t['debit_ledger']} Cr:{t['credit_ledger']} "
                  f"next_due={t['next_due']}")
        return

    if cmd == "ocr-scan":
        from core.feature_flags import check_feature
        check_feature("tally_writeback")
        from ai.ocr_bill_scanning import extract_and_create_voucher
        result = extract_and_create_voucher(
            args.file,
            write_to_tally=args.write_to_tally and not args.dry_run,
            confirm_tally_write=True,
        )
        print(f"OCR Scan: {args.file}")
        print(f"  Extracted: {result.get('extracted', {})}")
        if result.get("voucher_preview"):
            v = result["voucher_preview"]
            print(f"  Voucher Preview: {v['voucher_type']} #{v['voucher_number']} "
                  f"₹{v['amount']:,.2f}")
        if result.get("tally_result"):
            tr = result["tally_result"]
            print(f"  Tally Result: {'✓ created' if tr['success'] else '✗ failed: ' + tr['message']}")
        return

    if cmd == "import-bank-tally":
        from core.feature_flags import check_feature
        check_feature("tally_writeback")
        from integrations.bank_statement.importer import import_bank_statement
        result = import_bank_statement(
            args.file,
            write_to_tally=not args.dry_run,
            confirm_tally_write=not args.no_confirm,
            bank_ledger=args.bank_ledger,
        )
        print(f"Bank Statement Import → Tally:")
        print(f"  File: {result['file']}")
        print(f"  Format: {result['format']}")
        print(f"  Lines: {result['count']}")
        if result.get("tally_write_result"):
            tw = result["tally_write_result"]
            print(f"  Tally Write: {tw.get('created', 0)} created, "
                  f"{tw.get('failed', 0)} failed")
        return

    # Tier B - dispatch
    if cmd == "batch-tracking":
        from core.feature_flags import check_feature
        check_feature("batch_expiry_tracking")
        from reports.batch_tracking import generate_batch_report
        result = generate_batch_report()
        s = result["summary"]
        print(f"Batch Tracking Report (as on {result['as_on']})")
        print(f"  Total batches:      {s['total_batches']}")
        print(f"  Total items:        {s['total_items']}")
        print(f"  Expiring (30 days): {s['expiring_within_30_days']}")
        print(f"  Already expired:    {s['already_expired']}")
        if result["expiring_soon"]:
            print(f"\n--- Expiring Soon ---")
            for b in result["expiring_soon"][:10]:
                print(f"  [{b['urgency']}] {b['stock_item']} batch={b['batch_number']} "
                      f"exp={b['expiry_date']} ({b['days_until_expiry']}d) qty={b['qty']}")
        return

    if cmd == "batch-expiry-alerts":
        from core.feature_flags import check_feature
        check_feature("batch_expiry_tracking")
        from reports.batch_tracking import get_expiry_alerts, get_expired_batches
        alerts = get_expiry_alerts(days_ahead=args.days)
        expired = get_expired_batches()
        print(f"Expiry Alerts (next {args.days} days):")
        print(f"  Expiring soon: {len(alerts)}")
        print(f"  Already expired: {len(expired)}")
        for a in alerts[:10]:
            print(f"  [{a['urgency']}] {a['stock_item']} batch={a['batch_number']} "
                  f"exp={a['expiry_date']} ({a['days_until_expiry']}d)")
        return

    if cmd == "pharma-batches":
        from core.feature_flags import check_feature
        check_feature("pharma_batch_tracking")
        from reports.pharma_batch import generate_pharma_batch_report
        result = generate_pharma_batch_report()
        s = result["summary"]
        print(f"Pharma Batch Report (as on {result['as_on']})")
        print(f"  Total pharma items: {s['total_pharma_items']}")
        print(f"  Total batches:      {s['total_batches']}")
        print(f"  Near expiry (3mo):  {s['near_expiry_3_months']}")
        print(f"  Total MRP value:    ₹{s['total_mrp_value']:,.2f}")
        if result["near_expiry_with_discount_suggestions"]:
            print(f"\n--- Near Expiry Discount Suggestions ---")
            for n in result["near_expiry_with_discount_suggestions"][:10]:
                print(f"  {n['stock_item']} batch={n['batch_number']} "
                      f"exp={n['expiry_date']} ({n['days_left']}d) "
                      f"MRP=₹{n['mrp']} → sale at ₹{n['suggested_sale_price']} "
                      f"({n['suggested_discount_pct']}% off)")
        return

    if cmd == "neft-rtgs":
        from core.feature_flags import check_feature
        check_feature("neft_rtgs_extraction")
        from reports.neft_rtgs import generate_neft_rtgs_report
        result = generate_neft_rtgs_report(args.date_from, args.date_to)
        s = result["summary"]
        print(f"NEFT/RTGS Report ({result['from']} to {result['to']})")
        print(f"  Total vouchers scanned: {s['total_vouchers_scanned']}")
        print(f"  With payment reference: {s['with_payment_reference']}")
        print(f"  By type: {s['by_type']}")
        for tx in result["transactions"][:10]:
            print(f"  [{tx['payment_type']}] {tx['voucher_date']} "
                  f"#{tx['voucher_number']} ref={tx['reference']} "
                  f"₹{tx['amount']:,.2f}")
        return

    if cmd == "bill-wise-outstanding":
        from core.feature_flags import check_feature
        check_feature("bill_wise_outstanding")
        from reports.bill_wise_outstanding import generate_bill_wise_outstanding
        result = generate_bill_wise_outstanding(args.party_type, args.as_on)
        s = result["summary"]
        print(f"Bill-wise Outstanding ({args.party_type}) as on {result['as_on']}")
        print(f"  Total bills:       {s['total_bills']}")
        print(f"  Total outstanding: ₹{s['total_outstanding']:,.2f}")
        print(f"  Total settled:     ₹{s['total_settled']:,.2f}")
        print(f"  Unique parties:    {s['unique_parties']}")
        print(f"\n--- Aging ---")
        for bucket, amount in result["aging_summary"].items():
            print(f"  {bucket}: ₹{amount:,.2f}")
        return

    if cmd == "payment-reminders":
        from core.feature_flags import check_feature
        check_feature("payment_reminders")
        from services.payment_reminders import send_reminders
        result = send_reminders(
            channels=args.channels,
            dry_run=args.dry_run,
            credit_period_days=args.credit_period,
        )
        print(f"Payment Reminders ({'dry run' if args.dry_run else 'live'})")
        print(f"  Channels: {result['channels']}")
        print(f"  Reminders identified: {result['reminders_identified']}")
        for r in result["sent"][:5]:
            print(f"  -> {r['party']} bill={r['bill_number']} "
                  f"₹{r['amount']:,.2f} stage={r['stage']}")
        return

    if cmd == "hsn-suggest":
        from core.feature_flags import check_feature
        check_feature("hsn_auto_suggest")
        from core.hsn_suggest import suggest_hsn, suggest_for_missing_items
        if args.item:
            result = suggest_hsn(args.item)
            if result["suggested_hsn"]:
                print(f"Item: {args.item}")
                print(f"  HSN: {result['suggested_hsn']}")
                print(f"  Description: {result['suggested_description']}")
                print(f"  GST rate: {result['suggested_gst_rate']}%")
                print(f"  Confidence: {result['confidence']}")
                print(f"  Matched keyword: {result['matched_keyword']}")
            else:
                print(f"No suggestion for '{args.item}' (confidence: {result['confidence']})")
        else:
            result = suggest_for_missing_items()
            print(f"Items without HSN: {result['total_items_without_hsn']}")
            print(f"With suggestion: {result['items_with_suggestion']}")
            for s in result["suggestions"][:15]:
                if s["suggested_hsn"]:
                    print(f"  {s['item_name'][:30]:<30} -> HSN {s['suggested_hsn']} "
                          f"({s['suggested_gst_rate']}%) conf={s['confidence']}")
        return

    if cmd == "hsn-master":
        from core.hsn_suggest import list_hsn_master
        result = list_hsn_master()
        print(f"HSN Master ({result['total_entries']} entries):")
        for e in result["entries"]:
            print(f"  {e['hsn']:<8} {e['gst_rate']}%  {e['description'][:40]:<40} "
                  f"keywords: {e['keywords'][:3]}")
        return

    if cmd == "voucher-workflow":
        from core.feature_flags import check_feature
        check_feature("voucher_approval_workflow")
        from core.voucher_workflow import set_voucher_status, get_voucher_status
        action_map = {
            "submit": "pending",
            "approve": "approved",
            "reject": "rejected",
            "post": "posted",
            "reset-to-draft": "draft",
        }
        if args.action == "status":
            status = get_voucher_status(args.voucher_id)
            print(f"Voucher {args.voucher_id} status: {status}")
        else:
            new_status = action_map[args.action]
            result = set_voucher_status(
                args.voucher_id, new_status, user=args.by, note=args.note
            )
            if result["transitioned"]:
                print(f"Voucher {args.voucher_id}: {result['old_status']} -> "
                      f"{result['new_status']} by {args.by}")
            else:
                print(f"Failed: {result.get('error')}")
        return

    if cmd == "pending-approvals":
        from core.feature_flags import check_feature
        check_feature("voucher_approval_workflow")
        from core.voucher_workflow import get_pending_approvals
        rows = get_pending_approvals()
        print(f"Pending approvals ({len(rows)}):")
        for r in rows:
            print(f"  #{r['id']} {r['voucher_type']} #{r['voucher_number']} "
                  f"date={r['voucher_date']} party={r['party']} amount=₹{r['amount']}")
        return

    if cmd == "workflow-summary":
        from core.feature_flags import check_feature
        check_feature("voucher_approval_workflow")
        from core.voucher_workflow import get_workflow_summary
        result = get_workflow_summary()
        print(f"Workflow Summary:")
        for status, info in result["by_status"].items():
            print(f"  {status}: {info['count']} vouchers, "
                  f"₹{info['total_value']:,.2f}")
        return

    if cmd == "edit-log":
        from core.feature_flags import check_feature
        check_feature("edit_log_field_level")
        from services.edit_log import get_field_change_history
        entries = get_field_change_history(
            entity_type=args.entity_type,
            field_name=args.field,
            limit=args.limit,
        )
        print(f"Edit Log ({len(entries)} entries):")
        for e in entries:
            print(f"  {e['timestamp']} [{e['entity_type']}/{e['entity_id']}] "
                  f"{e['field_name']}: {e['old_value']} -> {e['new_value']} "
                  f"by={e['user']}")
        return

    if cmd == "grant-permission":
        from core.feature_flags import check_feature
        check_feature("module_level_permissions")
        from core.module_permissions import grant_permission
        grant_permission(args.username, args.module, args.level, args.by)
        print(f"Permission granted: {args.username} -> {args.module} ({args.level})")
        return

    if cmd == "grant-role":
        from core.feature_flags import check_feature
        check_feature("module_level_permissions")
        from core.module_permissions import grant_default_permissions
        grant_default_permissions(args.username, role=args.role)
        print(f"Role '{args.role}' permissions applied to {args.username}")
        return

    if cmd == "permission-matrix":
        from core.feature_flags import check_feature
        check_feature("module_level_permissions")
        from core.module_permissions import get_permission_matrix, MODULES
        matrix = get_permission_matrix()
        if not matrix:
            print("No explicit permissions set. Default: admin access for everyone.")
            return
        print(f"Permission Matrix:")
        # Header
        print(f"  {'User':<15}", end="")
        for m in MODULES:
            print(f" {m[:8]:<8}", end="")
        print()
        for username, perms in matrix.items():
            print(f"  {username[:15]:<15}", end="")
            for m in MODULES:
                level = perms.get(m, "-")[:1]
                print(f" {level:<8}", end="")
            print()
        return

    if cmd == "branch-pl":
        from core.feature_flags import check_feature
        check_feature("multi_branch_reports")
        from reports.multi_branch import generate_branch_pl
        result = generate_branch_pl(args.branch, args.date_from, args.date_to)
        print(f"Branch P&L ({result['from']} to {result['to']})")
        print(f"Total branches: {result['total_branches']}")
        for b in result["branches"]:
            print(f"  {b['branch']:<25} income=₹{b['income']:>10,.2f} "
                  f"expense=₹{b['expenses']:>10,.2f} net=₹{b['net_profit']:>10,.2f} "
                  f"margin={b['margin_pct']}%")
        return

    if cmd == "branch-dashboard":
        from core.feature_flags import check_feature
        check_feature("branch_performance_dashboard")
        from reports.branch_performance import generate_branch_performance_dashboard
        result = generate_branch_performance_dashboard(args.date_from, args.date_to)
        print(f"Branch Performance Dashboard ({result['from']} to {result['to']})")
        print(f"Total branches: {result['total_branches']}")
        h = result["highlights"]
        print(f"\n--- Highlights ---")
        print(f"  Best revenue:    {h['best_revenue_branch']} (₹{h['best_revenue_value']:,.2f})")
        print(f"  Worst revenue:   {h['worst_revenue_branch']} (₹{h['worst_revenue_value']:,.2f})")
        print(f"  Best margin:     {h['best_margin_branch']} ({h['best_margin_pct']}%)")
        print(f"  Best profit:     {h['best_profit_branch']} (₹{h['best_profit_value']:,.2f})")
        return

    if cmd == "financial-statements":
        from core.feature_flags import check_feature
        check_feature(
            "financial_statements_icai" if args.type == "nce"
            else "financial_statements_schedule_iii"
        )
        from reports.financial_statements import generate_icai_financial_statements
        result = generate_icai_financial_statements(
            date_from=args.date_from, date_to=args.date_to,
            entity_type=args.type,
        )
        print(f"Financial Statements ({result['format']})")
        print(f"  Period: {result['from']} to {result['to']}")
        pl = result["profit_and_loss"]
        print(f"\n--- P&L ---")
        print(f"  Revenue:       ₹{pl['revenue']['sales']:,.2f}")
        print(f"  Other expenses: ₹{pl['expenses']['other_expenses']:,.2f}")
        print(f"  Net profit:    ₹{pl['net_profit']:,.2f}")
        bs = result["balance_sheet"]
        print(f"\n--- Balance Sheet ---")
        print(f"  Equity & Liab: ₹{bs['totals']['equity_and_liabilities_total']:,.2f}")
        print(f"  Assets:        ₹{bs['totals']['assets_total']:,.2f}")
        print(f"  Difference:    ₹{bs['difference']:,.2f}")
        return

    if cmd == "construction-projects":
        from core.feature_flags import check_feature
        check_feature("construction_project_accounting")
        from reports.construction_project import generate_project_report
        result = generate_project_report(args.project, args.as_on)
        print(f"Construction Projects ({result['total_projects']} projects)")
        for p in result["projects"]:
            a = p["actuals"]
            print(f"  {p['project_name'][:25]:<25} customer={p['customer'] or '-'}")
            print(f"    Revenue: ₹{a['revenue']:,.2f}  Cost: ₹{a['total_cost']:,.2f}  "
                  f"Profit: ₹{a['profit']:,.2f}  Margin: {a['margin_pct']}%")
        return

    if cmd == "construction-project-create":
        from core.feature_flags import check_feature
        check_feature("construction_project_accounting")
        from reports.construction_project import create_project
        from core.company_context import get_current_company_id
        pid = create_project(
            company_id=get_current_company_id(),
            project_name=args.name,
            customer=args.customer,
            location=args.location,
            contract_value=args.contract_value,
        )
        print(f"Project created: ID={pid}, name='{args.name}'")
        return

    if cmd == "amazon-sync":
        from core.feature_flags import check_feature
        check_feature("amazon_data_import")
        from integrations.amazon.client import sync_orders
        result = sync_orders(args.date_from, args.date_to, args.marketplace)
        if result.get("stub"):
            print(f"[STUB] Amazon sync not yet implemented")
            print(f"  Marketplace: {result.get('marketplace')}")
            print(f"  Message: {result.get('message')}")
        elif result.get("error"):
            print(f"ERROR: {result['error']}")
            print(f"Setup: {result.get('setup_instructions', '')}")
        else:
            print(f"Amazon sync complete: {result}")
        return

    if cmd == "amazon-marketplaces":
        from integrations.amazon.client import list_supported_marketplaces
        result = list_supported_marketplaces()
        print("Supported Amazon marketplaces:")
        for m in result["marketplaces"]:
            print(f"  {m['code']:<5} {m['id']}")
        return

    if cmd == "pos-sync":
        from core.feature_flags import check_feature
        check_feature("retail_pos_integration")
        from integrations.pos.client import sync_daily_sales
        result = sync_daily_sales(args.sale_date, args.provider)
        if result.get("stub"):
            print(f"[STUB] POS sync not yet implemented")
            print(f"  Date: {result.get('sale_date')}")
            print(f"  Message: {result.get('message')}")
        elif result.get("error"):
            print(f"ERROR: {result['error']}")
            print(f"Setup: {result.get('setup', '')}")
        else:
            print(f"POS sync complete: {result}")
        return

    if cmd == "pos-providers":
        from integrations.pos.client import list_supported_providers
        result = list_supported_providers()
        print("Supported POS providers:")
        for p in result["providers"]:
            print(f"  {p['code']:<12} {p['name']}")
        return

    # ===== Write-back commands =====
    if cmd == "write-voucher":
        from core.feature_flags import check_feature
        check_feature("tally_write_vouchers")
        from core.tally_writer import create_voucher
        from datetime import datetime as _dt

        # Parse date
        vdate_str = args.vdate.replace("-", "")

        # Build ledger allocations
        allocations = [{"ledger": name, "amount": float(amount)}
                       for name, amount in args.ledger]

        voucher = {
            "voucher_type": args.type,
            "voucher_number": args.number,
            "voucher_date": vdate_str,
            "party": args.party,
            "narration": args.narration,
            "ledger_allocations": allocations,
            "inventory_allocations": [],
        }

        result = create_voucher(voucher, dry_run=args.dry_run, user="cli")
        if result.get("dry_run"):
            print(f"[DRY RUN] Would create {args.type}/{args.number} in Tally")
            print(f"  Ledger allocations: {len(allocations)}")
            for a in allocations:
                sign = "Dr" if a["amount"] > 0 else "Cr"
                print(f"    {a['ledger']}: ₹{abs(a['amount']):.2f} ({sign})")
        elif result.get("success"):
            print(f"✓ Voucher {args.type}/{args.number} created in Tally")
            if result.get("created_ids"):
                print(f"  Tally IDs: {result['created_ids']}")
        else:
            print(f"✗ Failed: {result.get('errors', [])}")
        return

    if cmd == "write-ledger":
        from core.feature_flags import check_feature
        check_feature("tally_write_vouchers")
        from core.tally_writer import create_ledger
        result = create_ledger(
            {"name": args.name, "parent": args.parent,
             "opening_balance": args.opening},
            dry_run=args.dry_run, user="cli",
        )
        if result.get("success"):
            print(f"✓ Ledger '{args.name}' created in Tally")
        else:
            print(f"✗ Failed: {result.get('errors', [])}")
        return

    if cmd == "write-stock-item":
        from core.feature_flags import check_feature
        check_feature("tally_write_vouchers")
        from core.tally_writer import create_stock_item
        result = create_stock_item(
            {"name": args.name, "parent": args.parent, "uom": args.uom},
            dry_run=args.dry_run, user="cli",
        )
        if result.get("success"):
            print(f"✓ Stock item '{args.name}' created in Tally")
        else:
            print(f"✗ Failed: {result.get('errors', [])}")
        return

    if cmd == "cancel-voucher":
        from core.feature_flags import check_feature
        check_feature("tally_write_vouchers")
        from core.tally_writer import cancel_voucher
        result = cancel_voucher(args.type, args.number,
                                 dry_run=args.dry_run, user="cli")
        if result.get("success"):
            print(f"✓ Voucher {args.type}/{args.number} cancelled in Tally")
        else:
            print(f"✗ Failed: {result.get('errors', [])}")
        return

    if cmd == "excel-to-tally":
        from core.feature_flags import check_feature
        check_feature("tally_write_excel_import")
        from modules.imports.excel_voucher_import import import_vouchers_from_excel
        result = import_vouchers_from_excel(
            args.file, dry_run=args.dry_run, write_to_tally=True,
        )
        print(f"Excel → Tally {'(dry run)' if args.dry_run else ''}:")
        print(f"  Total rows: {result['total_rows']}")
        print(f"  Imported to Tally: {result.get('imported', 0)}")
        print(f"  Skipped: {result.get('skipped', 0)}")
        if result.get("tally_write_results"):
            tw = result["tally_write_results"]
            print(f"  Tally created: {tw.get('created_count', 0)}")
            print(f"  Tally failed: {tw.get('failed_count', 0)}")
            if tw.get("failed"):
                print(f"  Failures:")
                for f in tw["failed"][:5]:
                    print(f"    {f.get('voucher_type')}/{f.get('voucher_number')}: {f.get('errors', [])}")
        return

    if cmd == "scan-to-tally":
        from core.feature_flags import check_feature
        check_feature("tally_write_ocr")
        from ai.ocr_tally_write import scan_to_tally, is_ocr_available
        if not is_ocr_available():
            print("⚠ OCR libraries not installed.")
            print("Install: pip install pytesseract pillow PyMuPDF")
            print("Also: apt-get install tesseract-ocr")
            return
        result = scan_to_tally(args.file, party_ledger=args.party,
                                dry_run=args.dry_run, user="cli")
        if result.get("error"):
            print(f"✗ Error: {result['error']}")
        else:
            ed = result.get("extracted_data", {})
            print(f"OCR extracted:")
            print(f"  Invoice #: {ed.get('invoice_number')}")
            print(f"  Date: {ed.get('invoice_date')}")
            print(f"  Party: {ed.get('party')}")
            print(f"  Total: ₹{ed.get('total_amount', 'N/A')}")
            print(f"  GSTIN: {ed.get('gstin', 'N/A')}")
            print(f"  Confidence: {ed.get('confidence')}")
            if result.get("dry_run"):
                print(f"\n[DRY RUN] Would create {ed.get('voucher_type')} voucher in Tally")
            elif result.get("tally_result", {}).get("success"):
                print(f"\n✓ Voucher created in Tally")
            else:
                print(f"\n✗ Failed: {result.get('tally_result', {}).get('errors', [])}")
        return

    if cmd == "bank-to-tally":
        from core.feature_flags import check_feature
        check_feature("tally_write_bank_statement")
        from integrations.bank_statement.tally_write import bank_statement_to_tally
        result = bank_statement_to_tally(
            args.file, bank_ledger=args.bank_ledger,
            default_party=args.default_party,
            dry_run=args.dry_run, user="cli",
        )
        print(f"Bank → Tally {'(dry run)' if args.dry_run else ''}:")
        print(f"  Statement lines: {result.get('statement_lines', 0)}")
        print(f"  Vouchers to create: {result.get('vouchers_to_create', 0)}")
        print(f"  Created: {result.get('created_count', 0)}")
        print(f"  Failed: {result.get('failed_count', 0)}")
        return

    if cmd == "recurring-create":
        from core.feature_flags import check_feature
        check_feature("tally_write_recurring")
        from modules.recurring_vouchers import create_recurring_voucher
        allocations = [{"ledger": name, "amount": float(amount)}
                       for name, amount in args.ledger]
        rid = create_recurring_voucher(
            name=args.name, voucher_type=args.type, party=args.party,
            amount=args.amount, ledger_allocations=allocations,
            recurrence_type=args.recurrence, start_date=args.start,
        )
        print(f"Recurring voucher created: ID={rid}")
        print(f"  Name: {args.name}")
        print(f"  Type: {args.type} ₹{args.amount}")
        print(f"  Party: {args.party}")
        print(f"  Recurrence: {args.recurrence}")
        print(f"  Start: {args.start}")
        return

    if cmd == "recurring-list":
        from core.feature_flags import check_feature
        check_feature("tally_write_recurring")
        from modules.recurring_vouchers import list_recurring_vouchers
        vouchers = list_recurring_vouchers()
        print(f"Recurring vouchers ({len(vouchers)}):")
        for v in vouchers:
            print(f"  #{v['id']} {v['name']:<20} {v['voucher_type']} ₹{v['amount']} "
                  f"{v['recurrence_type']} next_due={v['next_due_date']} "
                  f"active={'✓' if v['is_active'] else '✗'}")
        return

    if cmd == "recurring-generate":
        from core.feature_flags import check_feature
        check_feature("tally_write_recurring")
        from modules.recurring_vouchers import generate_due_vouchers
        result = generate_due_vouchers(as_on=args.as_on, dry_run=args.dry_run)
        print(f"Recurring vouchers {'(dry run)' if args.dry_run else ''}:")
        print(f"  Due: {result['due']}")
        print(f"  Generated: {result['generated']}")
        print(f"  Failed: {result['failed']}")
        for d in result.get("details", [])[:10]:
            status = "✓" if d.get("success", d.get("dry_run")) else "✗"
            print(f"  {status} {d.get('name', '?')} → {d.get('voucher_number', '?')} ₹{d.get('amount', 0)}")
        return

    # Wave 9 - AI
    if cmd == "detect-duplicates":
        from ai.duplicate_detection import detect_duplicates
        result = detect_duplicates()
        print(f"Checked {result['total_vouchers_checked']} vouchers")
        print(f"Suspected duplicates: {result['count']}")
        for s in result["suspected_duplicates"][:10]:
            print(f"  Confidence {s['confidence']}: "
                  f"#{s['voucher_1']['number']} <-> #{s['voucher_2']['number']} "
                  f"(amount {s['voucher_1']['amount']})")
        return

    if cmd == "detect-anomalies":
        from ai.anomaly_detection import detect_anomalies
        result = detect_anomalies()
        print(f"Anomalies: {result['count']} (out of {result['total_vouchers']} vouchers)")
        for a in result["anomalies"][:10]:
            print(f"  [{a['severity']}] {a['voucher_type']} #{a['voucher_number']} "
                  f"amount={a['amount']} (mean={a['mean_amount']}, z={a['z_score']})")
        return

    # Wave 7 - Infrastructure
    if cmd == "webhooks-list":
        from core.feature_flags import check_feature
        check_feature("webhook_system")
        from services.webhooks import list_webhooks
        hooks = list_webhooks()
        print(f"Webhooks ({len(hooks)}):")
        for h in hooks:
            print(f"  #{h['id']} {h['event']} -> {h['url']} "
                  f"(active={h['is_active']}, last_code={h['last_response_code']})")
        return

    if cmd == "webhooks-register":
        from core.feature_flags import check_feature
        check_feature("webhook_system")
        from services.webhooks import register_webhook
        register_webhook(args.url, args.event, args.secret)
        print(f"Webhook registered: {args.url} for {args.event}")
        return

    if cmd == "audit-log":
        from core.feature_flags import check_feature
        check_feature("audit_trail")
        from services.audit_trail import list_audit_entries
        entries = list_audit_entries(limit=20)
        print(f"Recent {len(entries)} audit entries:")
        for e in entries:
            print(f"  {e['timestamp']} [{e['action']}] "
                  f"{e.get('entity_type', '')}/{e.get('entity_id', '')} "
                  f"user={e.get('user', '-')}")
        return

    if cmd == "plugins-list":
        from core.feature_flags import check_feature
        check_feature("custom_plugins")
        from core.plugins import list_plugins
        plugins = list_plugins()
        print(f"Plugins ({len(plugins)}):")
        for p in plugins:
            print(f"  {p.get('name')} ({p.get('type')}) - {p.get('description', '')}")
        return

    if cmd == "plugin-run":
        from core.plugins import run_plugin
        result = run_plugin(args.name, *args.args)
        print(f"Plugin {args.name} result: {result}")
        return

    # Wave 8 - Utilities
    if cmd == "backup":
        from pathlib import Path
        from scripts.backup import create_backup, prune_backups
        out = Path(args.output) if args.output else None
        path = create_backup(output_dir=out, compress=not args.no_compress)
        prune_backups(output_dir=out, keep=args.keep)
        print(f"Backup: {path}")
        return

    if cmd == "restore":
        from pathlib import Path
        from scripts.backup import restore_backup
        restore_backup(Path(args.backup_file))
        return

    # Phase 5
    if cmd == "runserver":
        import os
        os.environ.setdefault("DJANGO_SETTINGS_MODULE", "web.settings")
        import django
        from django.core.management import execute_from_command_line
        django.setup()
        execute_from_command_line(["manage.py", "runserver", "0.0.0.0:8000"])
        return

    if cmd == "run-scheduler":
        from scheduler.runner import run_scheduler
        run_scheduler()
        return

    if cmd == "schedule-sync":
        from scheduler.tasks import schedule_master_sync
        schedule_master_sync(args.every)
        print(f"Scheduled master sync every {args.every} seconds.")
        return

    print(f"Unknown command: {cmd}")
    sys.exit(2)


def main():
    parser = build_parser()
    args = parser.parse_args()
    try:
        dispatch(args)
    except Exception as exc:
        log.error("Command '%s' failed: %s", args.command, exc, exc_info=True)
        print(f"\nERROR: {exc}")
        sys.exit(1)


if __name__ == "__main__":
    main()
