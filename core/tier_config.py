"""
JTech Tally Bridge - Tier configuration

Defines which features belong to which tier. Used by the feature
flag system to decide whether to allow an operation.

Tiers (ascending):
    free        - default, no license needed
    trial       - 14-day Pro access (auto-granted on start-trial)
    pro         - paid, ₹499/month individual accountants
    business    - paid, ₹1,499/month SME finance teams
    enterprise  - paid, ₹4,999+/month large orgs

Each tier inherits all features from the tier below it.
"""

# Tier ordering (lower index = fewer features)
TIER_ORDER = ["free", "trial", "pro", "business", "enterprise"]


def tier_rank(tier: str) -> int:
    """Return numeric rank of a tier (higher = more features)."""

    try:
        return TIER_ORDER.index(tier.lower())
    except ValueError:
        return 0


def tier_at_least(actual: str, required: str) -> bool:
    """Check if `actual` tier meets or exceeds `required` tier."""

    return tier_rank(actual) >= tier_rank(required)


# ----------------------------------------------------------------------------
# Feature catalog
# ----------------------------------------------------------------------------
# Every feature that the bridge gates. Codename is what code calls
# via `is_enabled("feature_codename")`.
#
# Convention: lowercase snake_case. Group by theme in comments.

FREE_FEATURES = {
    # Core connector
    "masters_read",
    "sync_companies",
    "sync_runs_audit",
    "incremental_sync",

    # Voucher reads - free tier limited to last 3 months
    "vouchers_read_limited",     # 3 months back from today

    # Single company only
    "single_company",

    # Basic reports
    "report_trial_balance",
    "report_profit_loss",
    "report_balance_sheet",
    "report_reconciliation",

    # CLI access
    "cli_access",

    # Excel export of FREE-tier reports only
    "excel_export_basic",
}


# Trial tier = identical to Pro (14-day full Pro access)
TRIAL_FEATURES = FREE_FEATURES | {
    "vouchers_read_unlimited",
    "multi_company_3",
    "report_day_book",
    "report_ledger_statement",
    "report_aging",
    "excel_export_all",
    "bank_reconciliation_basic",
    "scheduled_sync_hourly",
    "email_notifications",
    "web_dashboard",
    "single_user_dashboard",
    # Future Pro features - trial users get full Pro preview
    "recurring_vouchers",
    "voucher_templates",
    "document_attachments",
    "bulk_excel_import",
    "stock_ageing",
    "compliance_calendar",
    "telegram_alerts",
    "slack_alerts",
}


PRO_FEATURES = TRIAL_FEATURES | {
    # Already in TRIAL_FEATURES but listed here for clarity
    "recurring_vouchers",
    "voucher_templates",
    "document_attachments",
    "bulk_excel_import",
    "stock_ageing",
    "compliance_calendar",
    "telegram_alerts",
    "slack_alerts",
    # Additional Pro features
    "bank_reconciliation_full",       # full BRS with cheque tracking
    "document_expiry_alerts",         # GST cert, PAN expiry
    "multi_godown_transfers",         # stock transfer reports
    "gstin_validation",               # GSTIN format validation
    "report_purchase_analysis",       # full FY purchase tracking
    # Tier A quick wins (Tally add-on gap closure)
    "cheque_printing",                # print cheques from payment vouchers
    "barcode_printing",               # generate barcodes for stock items
    "item_price_list",                # price list generation
    "godown_transfer_reports",        # stock transfer analysis
    "godown_stock_summary",           # godown-wise stock position
    "ratio_analysis",                 # financial ratios
    "mis_dashboard",                  # KPI dashboard
    "voucher_locking",                # lock/unlock vouchers
    "excel_bulk_import",              # import vouchers from Excel
    "tally_xml_import",               # import Tally-format JSON/XML
    "tally_writeback",                 # WRITE to TallyPrime (CREATE vouchers)
    # Tier B - Medium effort features
    "batch_expiry_tracking",          # batch-wise stock with expiry
    "pharma_batch_tracking",          # pharma-specific batch + MRP + mfg date
    "neft_rtgs_extraction",           # extract NEFT/RTGS references
    "bill_wise_outstanding",          # bill-by-bill outstanding tracking
    "payment_reminders",              # multi-channel payment reminders
    "hsn_auto_suggest",               # HSN suggestion from item name
    "voucher_approval_workflow",      # draft → pending → approved → posted
    "module_level_permissions",       # per-user module restrictions
    "edit_log_field_level",           # field-level change tracking
    "multi_branch_reports",           # branch-wise P&L, BS
    "branch_performance_dashboard",   # compare branches
    "financial_statements_icai",      # ICAI format statements
    "financial_statements_schedule_iii",  # Companies Act Schedule III
}


BUSINESS_FEATURES = PRO_FEATURES | {
    # Multi-entity
    "multi_company_10",
    "multi_user_5",

    # Compliance reports
    "report_gstr1",
    "report_gstr3b",
    "report_gst_summary",
    "report_gstr2b_recon",        # when implemented

    # Advanced accounting
    "cost_centre_pl",             # when implemented
    "cash_flow_statement",        # when implemented
    "comparative_reports",        # when implemented
    "budget_variance",            # when implemented

    # Multi-currency & RCM
    "multi_currency",             # when implemented
    "rcm_tracking",               # when implemented
    "tcs_tracking",               # when implemented

    # Customer/vendor portals
    "customer_portal",            # when implemented
    "vendor_portal",              # when implemented
    "wp_customer_portal",         # WordPress plugin variant
    "credit_limit_tracking",      # when implemented
    "credit_period_alerts",       # when implemented

    # Integrations
    "whatsapp_business",          # when implemented
    "bank_statement_import",      # when implemented
    "razorpay_sync",              # when implemented
    "paytm_sync",                 # when implemented
    "woocommerce_sync",           # when implemented
    "shopify_sync",               # when implemented
    "google_drive_backup",        # when implemented
    "metabase_dashboards",        # when implemented
    "powerbi_connector",          # Power BI connector

    # Inventory alerts
    "stock_reorder_alerts",       # when implemented
    "batch_expiry_alerts",        # when implemented
    "abc_analysis",               # Pareto analysis
    "dead_stock_identification",  # when implemented
    "inventory_valuation",        # FIFO/LIFO/weighted avg
    "barcode_scanning",           # inventory scanning
    "hsn_auto_suggest",           # HSN from item name

    # Workflow
    "voucher_approval_workflow",  # draft → approved → posted
    "year_end_closing_wizard",    # FY closing
    "msme_classification",        # MSME tracking
    # Industry-specific (Tier B)
    "amazon_data_import",         # Amazon seller data import
    "construction_project_accounting",  # project-wise cost tracking
    "retail_pos_integration",     # POS sync
}


ENTERPRISE_FEATURES = BUSINESS_FEATURES | {
    # Multi-entity
    "multi_company_unlimited",
    "multi_user_unlimited",

    # Compliance automation
    "einvoice_generation",        # when implemented
    "eway_bill_generation",       # when implemented
    "tds_returns",                # when implemented
    "gstr9_annual",               # when implemented
    "gstr9c_audit",               # when implemented
    "equalisation_levy",          # when implemented

    # Advanced accounting
    "multi_branch_consolidation", # when implemented
    "job_costing",                # when implemented
    "manufacturing_bom",          # when implemented
    "manufacturing_journal",      # BOM execution
    "wip_tracking",               # work in progress
    "fixed_asset_register",       # when implemented
    "fixed_asset_depreciation",   # depreciation calc
    "payroll_integration",        # when implemented
    "salary_vouchers",            # auto salary vouchers
    "leave_encashment",           # HR accounting

    # Automation
    "ocr_bill_scanning",          # when implemented

    # Platform features
    "custom_plugins",
    "audit_trail",                # when implemented
    "openapi_docs",               # when implemented
    "jwt_api_tokens",             # when implemented
    "webhook_system",             # when implemented
    "on_prem_deployment",
    "sso_google_microsoft",       # when implemented
    "2fa",                        # when implemented
    "sentry_monitoring",          # when implemented
    "custom_integrations",
    # Write-back capabilities (Tally CREATE)
    "tally_write_vouchers",           # create vouchers in Tally
    "tally_write_excel_import",       # Excel → Tally vouchers
    "tally_write_ocr",                # OCR scan → Tally vouchers
    "tally_write_bank_statement",     # Bank statement → Tally receipts
    "tally_write_amazon_pos",         # Amazon/POS → Tally sales
    "tally_write_recurring",          # auto-generate recurring vouchers
}


TIER_FEATURES = {
    "free": FREE_FEATURES,
    "trial": TRIAL_FEATURES,
    "pro": PRO_FEATURES,
    "business": BUSINESS_FEATURES,
    "enterprise": ENTERPRISE_FEATURES,
}


def features_for_tier(tier: str):
    """Return the set of features enabled for the given tier."""

    return TIER_FEATURES.get(tier.lower(), FREE_FEATURES)


def minimum_tier_for_feature(feature: str) -> str:
    """Return the lowest tier that includes the given feature."""

    for tier in TIER_ORDER:
        if feature in TIER_FEATURES[tier]:
            return tier
    raise ValueError(f"Unknown feature: {feature}")


# ----------------------------------------------------------------------------
# Tier limits (numerical caps)
# ----------------------------------------------------------------------------

TIER_LIMITS = {
    "free": {
        "max_companies": 1,
        "max_users": 1,
        "voucher_history_days": 90,    # 3 months
        "max_sync_runs_per_day": 5,
    },
    "trial": {
        "max_companies": 3,
        "max_users": 1,
        "voucher_history_days": None,  # unlimited
        "max_sync_runs_per_day": None,
        "trial_duration_days": 14,
    },
    "pro": {
        "max_companies": 3,
        "max_users": 1,
        "voucher_history_days": None,
        "max_sync_runs_per_day": None,
    },
    "business": {
        "max_companies": 10,
        "max_users": 5,
        "voucher_history_days": None,
        "max_sync_runs_per_day": None,
    },
    "enterprise": {
        "max_companies": None,         # unlimited
        "max_users": None,
        "voucher_history_days": None,
        "max_sync_runs_per_day": None,
    },
}


def get_limit(tier: str, limit_name: str):
    """Return a numerical limit for the tier, or None if unlimited."""

    return TIER_LIMITS.get(tier.lower(), TIER_LIMITS["free"]).get(limit_name)


# Trial configuration
TRIAL_DURATION_DAYS = 14
TRIAL_TIER = "trial"
TRIAL_FEATURES_SET = TRIAL_FEATURES

# License configuration
LICENSE_DURATION_DAYS = 365
LICENSE_GRACE_PERIOD_DAYS = 7
