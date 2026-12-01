"""Dashboard views - server-rendered HTML"""

from datetime import datetime
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login as auth_login, logout as auth_logout
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_protect

from storage.company_registry import (
    list_companies, select_company, get_selected_company, sync_companies,
)
from storage.repositories import (
    list_ledgers, list_groups, list_voucher_types,
    list_stock_items, list_godowns,
)
from storage.repositories.voucher_repo import list_vouchers
from web.api.connection_profiles import list_profiles


def _parse(s):
    if not s:
        return None
    try:
        return datetime.strptime(s, "%Y-%m-%d").date()
    except ValueError:
        return None


@login_required
def index(request):
    company = get_selected_company()
    companies = list_companies()
    profiles = list_profiles()
    return render(request, "dashboard/index.html", {
        "company": company,
        "companies": companies,
        "profiles": profiles,
    })


@login_required
def sync_companies_action(request):
    """Trigger company discovery from Tally (legacy POST handler)."""

    if request.method == "POST":
        sync_companies()
    return redirect("dashboard:index")


@login_required
def select(request, company_id):
    select_company(company_id)
    return redirect("dashboard:index")


@login_required
def ledgers_view(request):
    company = get_selected_company()
    rows = list_ledgers(company["id"]) if company else []
    return render(request, "dashboard/ledgers.html", {
        "company": company,
        "ledgers": rows,
        "count": len(rows),
    })


@login_required
def groups_view(request):
    company = get_selected_company()
    rows = list_groups(company["id"]) if company else []
    return render(request, "dashboard/groups.html", {
        "company": company,
        "groups": rows,
        "count": len(rows),
    })


@login_required
def voucher_types_view(request):
    company = get_selected_company()
    rows = list_voucher_types(company["id"]) if company else []
    return render(request, "dashboard/voucher_types.html", {
        "company": company,
        "voucher_types": rows,
        "count": len(rows),
    })


@login_required
def stock_items_view(request):
    company = get_selected_company()
    rows = list_stock_items(company["id"]) if company else []
    return render(request, "dashboard/stock_items.html", {
        "company": company,
        "stock_items": rows,
        "count": len(rows),
    })


@login_required
def vouchers_view(request):
    company = get_selected_company()
    date_from = _parse(request.GET.get("from"))
    date_to = _parse(request.GET.get("to"))
    vtype = request.GET.get("type")
    rows = list_vouchers(company["id"], date_from, date_to, vtype) if company else []
    return render(request, "dashboard/vouchers.html", {
        "company": company,
        "vouchers": rows[:500],  # limit for UI sanity
        "count": len(rows),
        "filters": {
            "from": request.GET.get("from", ""),
            "to": request.GET.get("to", ""),
            "type": vtype or "",
        },
    })


@login_required
def license_view(request):
    """License management page: status + upload + start trial."""

    from core.licensing import get_active_license
    from core.feature_flags import current_tier
    from core.tier_config import (
        TIER_LIMITS, TRIAL_DURATION_DAYS, LICENSE_GRACE_PERIOD_DAYS,
        features_for_tier,
    )
    from storage.license_state import get_trial_started_at

    lic = get_active_license()
    tier = current_tier()
    trial_started = get_trial_started_at()
    features = sorted(features_for_tier(tier))
    limits = TIER_LIMITS.get(tier, TIER_LIMITS["free"])

    # Compute trial status
    trial_info = None
    if trial_started:
        from datetime import datetime, timedelta, timezone
        try:
            started = datetime.fromisoformat(trial_started)
            end = started + timedelta(days=TRIAL_DURATION_DAYS)
            now = datetime.now(timezone.utc)
            trial_info = {
                "started_at": started.isoformat(),
                "expires_at": end.isoformat(),
                "days_left": max(0, (end - now).days),
                "expired": now > end,
            }
        except Exception:
            trial_info = {"started_at": trial_started}

    return render(request, "dashboard/license.html", {
        "license": lic,
        "tier": tier,
        "is_free": tier == "free",
        "is_paid": tier in ("pro", "business", "enterprise"),
        "is_trial": tier == "trial",
        "trial_started": trial_started is not None,
        "trial_info": trial_info,
        "trial_duration_days": TRIAL_DURATION_DAYS,
        "grace_period_days": LICENSE_GRACE_PERIOD_DAYS,
        "features": features,
        "limits": limits,
    })


@csrf_protect
@login_required
def activate_license_action(request):
    """Handle license file upload from dashboard."""

    if request.method == "POST":
        from core.licensing import activate_license
        from core.exceptions import LicenseError

        uploaded = request.FILES.get("license_file")
        path = request.POST.get("license_path")

        try:
            if uploaded:
                import tempfile
                from pathlib import Path
                with tempfile.NamedTemporaryFile(
                    mode="wb", suffix=".lic", delete=False
                ) as tmp:
                    for chunk in uploaded.chunks():
                        tmp.write(uploaded)
                    tmp_path = tmp.name
                activate_license(tmp_path)
                Path(tmp_path).unlink(missing_ok=True)
            elif path:
                activate_license(path)
            else:
                return render(request, "dashboard/license.html", {
                    "error": "Provide a license file or path.",
                    "tier": "free",
                    "features": [],
                })
        except LicenseError as exc:
            return render(request, "dashboard/license.html", {
                "error": str(exc),
                "tier": "free",
                "features": [],
            })

    return redirect("dashboard:license")


@csrf_protect
@login_required
def start_trial_action(request):
    """Start 14-day Pro trial from dashboard."""

    if request.method == "POST":
        from storage.license_state import start_trial
        from core.exceptions import TrialAlreadyUsedError
        try:
            start_trial()
        except TrialAlreadyUsedError:
            pass  # Ignore - already started
    return redirect("dashboard:license")


@csrf_protect
@login_required
def deactivate_license_action(request):
    """Remove active license."""

    if request.method == "POST":
        from core.licensing import deactivate_license
        deactivate_license()
    return redirect("dashboard:license")


@login_required
def sync_view(request):
    """Sync history + data freshness dashboard page."""

    from services.sync_service import get_data_freshness, get_sync_history
    company = get_selected_company()
    runs = get_sync_history(limit=50)
    freshness = get_data_freshness()
    # Company dict from DB has last_master_sync_at / last_voucher_sync_at
    return render(request, "dashboard/sync.html", {
        "company": company,
        "runs": runs,
        "freshness": freshness,
    })


@login_required
def sync_masters(request):
    """Trigger parallel master sync from the web UI."""

    if request.method == "POST":
        from services.sync_service import sync_all_masters
        sync_all_masters(triggered_by="web")
    return redirect("dashboard:sync")


@login_required
def reports_view(request):
    company = get_selected_company()
    report = None
    report_type = request.GET.get("type", "trial_balance")
    date_from = _parse(request.GET.get("from"))
    date_to = _parse(request.GET.get("to"))
    as_on = _parse(request.GET.get("as_on"))

    if company:
        from services import report_service
        try:
            if report_type == "trial_balance":
                report = report_service.trial_balance(date_from, date_to)
            elif report_type == "profit_loss":
                report = report_service.profit_loss(date_from, date_to)
            elif report_type == "balance_sheet":
                report = report_service.balance_sheet(as_on or date_to)
            elif report_type == "aging":
                report = report_service.aging_report(
                    as_on or date_to,
                    party_type=request.GET.get("party_type", "both"),
                )
            elif report_type == "gstr1":
                report = report_service.gstr1(date_from, date_to)
            elif report_type == "gstr3b":
                report = report_service.gstr3b(date_from, date_to)
            elif report_type == "reconcile":
                report = report_service.reconcile()
        except Exception as exc:
            report = {"error": str(exc)}

    return render(request, "dashboard/reports.html", {
        "company": company,
        "report_type": report_type,
        "report": report,
        "filters": {
            "from": request.GET.get("from", ""),
            "to": request.GET.get("to", ""),
            "as_on": request.GET.get("as_on", ""),
            "party_type": request.GET.get("party_type", "both"),
        },
    })


@login_required
def profiles_view(request):
    profiles = list_profiles()
    return render(request, "dashboard/profiles.html", {
        "profiles": profiles,
    })


@csrf_protect
def login_view(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")
        user = authenticate(request, username=username, password=password)
        if user:
            auth_login(request, user)
            return redirect("dashboard:index")
        return render(request, "dashboard/login.html", {"form": {"errors": True}})
    return render(request, "dashboard/login.html", {"form": {}})


@login_required
def logout_view(request):
    auth_logout(request)
    return redirect("dashboard:login")


@csrf_protect
@login_required
def add_profile(request):
    if request.method == "POST":
        from web.api.connection_profiles import save_profile
        save_profile(
            name=request.POST.get("name", ""),
            host=request.POST.get("host", ""),
            port=int(request.POST.get("port", 9000)),
            active=request.POST.get("active") == "on",
        )
    return redirect("dashboard:profiles")


# ============================================================================
# Tier A + B dashboard pages
# ============================================================================

@login_required
def mis_dashboard_view(request):
    """MIS dashboard with KPIs."""
    from services.report_service import mis_dashboard, freshness
    company = get_selected_company()
    try:
        report = mis_dashboard() if company else None
    except Exception as exc:
        report = {"error": str(exc)}
    return render(request, "dashboard/mis_dashboard.html", {
        "company": company, "report": report,
    })


@login_required
def ratio_analysis_view(request):
    """Financial ratio analysis."""
    from services.report_service import ratio_analysis
    company = get_selected_company()
    try:
        report = ratio_analysis() if company else None
    except Exception as exc:
        report = {"error": str(exc)}
    return render(request, "dashboard/ratio_analysis.html", {
        "company": company, "report": report,
    })


@login_required
def batch_tracking_view(request):
    """Batch & expiry tracking."""
    from reports.batch_tracking import generate_batch_report, get_expiry_alerts, get_expired_batches
    company = get_selected_company()
    try:
        if company:
            report = generate_batch_report()
            alerts = get_expiry_alerts(days_ahead=30)
            expired = get_expired_batches()
        else:
            report = alerts = expired = None
    except Exception as exc:
        report = {"error": str(exc)}
        alerts = expired = []
    return render(request, "dashboard/batch_tracking.html", {
        "company": company, "report": report,
        "alerts": alerts, "expired": expired,
    })


@login_required
def bill_wise_view(request):
    """Bill-by-bill outstanding."""
    from reports.bill_wise_outstanding import generate_bill_wise_outstanding
    from datetime import date as _date, datetime as _dt
    company = get_selected_company()
    party_type = request.GET.get("party_type", "debtors")
    as_on_str = request.GET.get("as_on")
    as_on = _date.fromisoformat(as_on_str) if as_on_str else _date.today()
    try:
        report = generate_bill_wise_outstanding(party_type, as_on) if company else None
    except Exception as exc:
        report = {"error": str(exc)}
    return render(request, "dashboard/bill_wise.html", {
        "company": company, "report": report,
        "party_type": party_type, "as_on": as_on_str,
    })


@login_required
def neft_rtgs_view(request):
    """NEFT/RTGS extraction."""
    from reports.neft_rtgs import generate_neft_rtgs_report
    from datetime import date as _date
    company = get_selected_company()
    df_str = request.GET.get("from")
    dt_str = request.GET.get("to")
    df = _date.fromisoformat(df_str) if df_str else None
    dt = _date.fromisoformat(dt_str) if dt_str else None
    try:
        report = generate_neft_rtgs_report(df, dt) if company else None
    except Exception as exc:
        report = {"error": str(exc)}
    return render(request, "dashboard/neft_rtgs.html", {
        "company": company, "report": report,
        "from": df_str or "", "to": dt_str or "",
    })


@login_required
def branch_dashboard_view(request):
    """Branch performance dashboard."""
    from reports.branch_performance import generate_branch_performance_dashboard
    from datetime import date as _date
    company = get_selected_company()
    df_str = request.GET.get("from")
    dt_str = request.GET.get("to")
    df = _date.fromisoformat(df_str) if df_str else None
    dt = _date.fromisoformat(dt_str) if dt_str else None
    try:
        report = generate_branch_performance_dashboard(df, dt) if company else None
    except Exception as exc:
        report = {"error": str(exc)}
    return render(request, "dashboard/branch_dashboard.html", {
        "company": company, "report": report,
        "from": df_str or "", "to": dt_str or "",
    })


@login_required
def financial_statements_view(request):
    """ICAI / Schedule III financial statements."""
    from reports.financial_statements import generate_icai_financial_statements
    from datetime import date as _date
    company = get_selected_company()
    entity_type = request.GET.get("type", "nce")
    df_str = request.GET.get("from")
    dt_str = request.GET.get("to")
    df = _date.fromisoformat(df_str) if df_str else None
    dt = _date.fromisoformat(dt_str) if dt_str else None
    try:
        report = generate_icai_financial_statements(df, dt, entity_type) if company else None
    except Exception as exc:
        report = {"error": str(exc)}
    return render(request, "dashboard/financial_statements.html", {
        "company": company, "report": report,
        "entity_type": entity_type,
        "from": df_str or "", "to": dt_str or "",
    })


@login_required
def workflow_view(request):
    """Voucher approval workflow dashboard."""
    from core.voucher_workflow import (
        get_pending_approvals, get_workflow_summary, list_vouchers_by_status,
    )
    company = get_selected_company()
    status = request.GET.get("status")
    try:
        pending = get_pending_approvals() if company else []
        summary = get_workflow_summary() if company else {}
        vouchers = list_vouchers_by_status(status) if status else []
    except Exception as exc:
        pending = []
        summary = {"error": str(exc)}
        vouchers = []
    return render(request, "dashboard/workflow.html", {
        "company": company, "pending": pending,
        "summary": summary, "vouchers": vouchers,
        "status_filter": status,
    })


@login_required
def permissions_view(request):
    """User permissions management."""
    from core.module_permissions import (
        get_permission_matrix, MODULES, LEVELS,
    )
    matrix = get_permission_matrix()
    return render(request, "dashboard/permissions.html", {
        "matrix": matrix, "modules": MODULES, "levels": LEVELS,
    })


@login_required
def edit_log_view(request):
    """Field-level edit log."""
    from services.edit_log import get_field_change_history, get_edit_summary
    entity_type = request.GET.get("entity_type")
    field = request.GET.get("field")
    limit = int(request.GET.get("limit", 50))
    entries = get_field_change_history(
        entity_type=entity_type, field_name=field, limit=limit,
    )
    summary = get_edit_summary(days=30)
    return render(request, "dashboard/edit_log.html", {
        "entries": entries, "summary": summary,
        "entity_type": entity_type or "", "field": field or "",
    })


@login_required
def audit_log_view(request):
    """Audit trail dashboard."""
    from services.audit_trail import list_audit_entries, audit_summary
    action = request.GET.get("action")
    entity_type = request.GET.get("entity_type")
    user = request.GET.get("user")
    limit = int(request.GET.get("limit", 100))
    entries = list_audit_entries(
        action=action, entity_type=entity_type, user=user, limit=limit,
    )
    summary = audit_summary(days=30)
    return render(request, "dashboard/audit_log.html", {
        "entries": entries, "summary": summary,
        "action": action or "", "entity_type": entity_type or "",
        "user": user or "",
    })


@login_required
def api_docs_view(request):
    """Redirect to Swagger UI."""
    from django.shortcuts import redirect as _redirect
    return _redirect("/api/docs/")


# Customer portal views (imported from portals module)
from web.portals.customer_portal import (
    portal_login, portal_dashboard,
)
