"""JTech Tally Bridge - API URL routes"""

from django.urls import path
from web.api import views

urlpatterns = [
    # Auth (session-based, kept for dashboard)
    path("auth/login/", views.api_login),
    path("auth/logout/", views.api_logout),
    # Note: JWT token endpoints at /api/auth/token/, /api/auth/token/refresh/,
    # /api/auth/token/verify/ are defined in web/urls.py

    # License (Wave 1)
    path("license/info/", views.license_info),
    path("license/activate/", views.activate_license_view),
    path("license/start-trial/", views.start_trial_view),
    path("license/deactivate/", views.deactivate_license_view),

    # Companies
    path("companies/", views.companies),
    path("companies/<int:company_id>/select/", views.select_company_view),
    path("companies/current/", views.current_company),

    # Sync operations (Tier 1.1, 1.2)
    path("sync/freshness/", views.freshness),
    path("sync/history/", views.sync_history),
    path("sync/masters/", views.sync_masters),
    path("sync/vouchers/", views.sync_vouchers_view),

    # Masters
    path("masters/", views.masters),
    path("ledgers/", views.ledgers),
    path("groups/", views.groups),
    path("voucher-types/", views.voucher_types),
    path("stock-items/", views.stock_items),

    # Transactions
    path("vouchers/", views.vouchers),

    # Reports (Phase 4 + Tier 2.6/2.8)
    path("reports/trial-balance/", views.trial_balance),
    path("reports/profit-loss/", views.profit_loss),
    path("reports/balance-sheet/", views.balance_sheet),
    path("reports/day-book/", views.day_book),
    path("reports/ledger-statement/<str:ledger_name>/", views.ledger_statement),
    path("reports/gst-summary/", views.gst_summary),
    path("reports/gstr1/", views.gstr1),
    path("reports/gstr3b/", views.gstr3b),
    path("reports/aging/", views.aging),
    path("reports/bank-reconciliation/", views.bank_reconciliation),
    path("reports/reconcile/", views.reconcile),

    # Tier A reports
    path("reports/stock-ageing/", views.stock_ageing_api),
    path("reports/compliance-calendar/", views.compliance_calendar_api),
    path("reports/ratio-analysis/", views.ratio_analysis),
    path("reports/mis-dashboard/", views.mis_dashboard),
    path("reports/purchase-analysis/", views.purchase_analysis_api),
    path("reports/price-list/", views.price_list),
    path("reports/godown-transfers/", views.godown_transfers),
    path("reports/godown-stock/", views.godown_stock),
    path("reports/branch-pl/", views.branch_pl),
    path("reports/branch-dashboard/", views.branch_dashboard),
    path("reports/financial-statements/", views.financial_statements),

    # Tier B reports
    path("reports/batch-tracking/", views.batch_tracking),
    path("reports/batch-expiry-alerts/", views.batch_expiry_alerts),
    path("reports/pharma-batches/", views.pharma_batches),
    path("reports/neft-rtgs/", views.neft_rtgs),
    path("reports/bill-wise-outstanding/", views.bill_wise_outstanding),
    path("reports/construction-projects/", views.construction_projects),

    # Cheque & Barcode
    path("cheque/banks/", views.cheque_banks),
    path("cheque/print/", views.cheque_print),
    path("barcodes/", views.barcodes),

    # GSTIN + HSN
    path("validate-gstin/", views.validate_gstin),
    path("hsn-suggest/", views.hsn_suggest),

    # Excel exports (Tier 2.7)
    path("export/<str:report_type>/", views.export_excel),

    # Admin
    path("admin/voucher-workflow/", views.voucher_workflow),
    path("admin/edit-log/", views.edit_log),
    path("admin/permissions/", views.permissions),
    path("admin/audit-log/", views.audit_log),
    path("admin/voucher-lock/", views.voucher_lock),
    path("admin/voucher-unlock/", views.voucher_unlock),
    path("admin/voucher-locked/", views.voucher_locked_list),
    path("admin/voucher-lock-period/", views.voucher_lock_period),
    path("admin/payment-reminders/", views.payment_reminders),
    path("admin/construction-project-create/", views.construction_project_create),

    # Integrations
    path("integrations/amazon/", views.amazon_sync),
    path("integrations/pos/", views.pos_sync),

    # AI
    path("ai/detect-duplicates/", views.detect_duplicates),
    path("ai/detect-anomalies/", views.detect_anomalies),

    # Connection profiles
    path("profiles/", views.profiles),
    path("profiles/<str:name>/", views.profile_detail),
    path("profiles/active/", views.active_profile),

    # Customer portal API
    path("portal/customers/", views.api_list_customers_portal),
    path("portal/statement/", views.api_customer_statement_portal),
    path("portal/outstanding/", views.api_customer_outstanding_portal),

    # Config status for all integrations
    path("integrations/status/", views.integration_status),
]
