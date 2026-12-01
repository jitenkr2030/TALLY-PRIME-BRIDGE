"""
JTech Tally Bridge - API views

All operations go through the services layer so views stay thin
and sync_runs audit logging is consistent across CLI / web /
scheduler.
"""

from datetime import datetime

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework import status
from django.contrib.auth import authenticate, login, logout
from django.views.decorators.csrf import csrf_exempt
from django.http import HttpResponse

from core.exceptions import FeatureNotLicensedError, LicenseError
from core.licensing import get_active_license, activate_license, deactivate_license
from core.feature_flags import current_tier, is_enabled
from core.tier_config import (
    features_for_tier, TIER_LIMITS, TRIAL_DURATION_DAYS, LICENSE_GRACE_PERIOD_DAYS,
)
from storage.company_registry import (
    sync_companies, list_companies, select_company, get_selected_company,
)
from storage.repositories import (
    list_ledgers, list_groups, list_voucher_types,
    list_stock_groups, list_stock_items, list_units,
    list_cost_centres, list_cost_categories, list_godowns,
)
from storage.repositories.voucher_repo import list_vouchers
from storage.sync_runs import list_sync_runs, get_sync_summary
from storage.license_state import (
    get_trial_started_at, start_trial, get_machine_fingerprint,
)
from services import sync_service, report_service
from web.api.connection_profiles import (
    list_profiles, save_profile, delete_profile, get_active_profile,
)


def _parse_date(s):
    if not s:
        return None
    try:
        return datetime.strptime(s, "%Y-%m-%d").date()
    except ValueError:
        return None


def _require_company():
    company = get_selected_company()
    if not company:
        return None, Response(
            {"detail": "No company selected"},
            status=status.HTTP_400_BAD_REQUEST,
        )
    return company, None


def _gate_call(fn, *args, **kwargs):
    """Call a gated service function. Returns (data, None) or (None, Response)."""

    try:
        return fn(*args, **kwargs), None
    except FeatureNotLicensedError as exc:
        return None, Response(
            {
                "detail": str(exc),
                "feature": exc.feature,
                "required_tier": exc.required_tier,
                "current_tier": exc.current_tier,
                "upgrade_url": "/license/",
            },
            status=status.HTTP_403_FORBIDDEN,
        )


# ---------- License ----------

@api_view(["GET"])
def license_info(request):
    """Return current license status + tier + features."""

    lic = get_active_license()
    tier = current_tier()
    trial_started = get_trial_started_at()

    payload = {
        "tier": tier,
        "is_free_tier": tier == "free",
        "is_paid_tier": tier in ("pro", "business", "enterprise"),
        "is_trial": tier == "trial",
        "features": sorted(features_for_tier(tier)),
        "limits": TIER_LIMITS.get(tier, TIER_LIMITS["free"]),
        "machine_fingerprint": get_machine_fingerprint()[:16] + "...",
        "trial_duration_days": TRIAL_DURATION_DAYS,
        "grace_period_days": LICENSE_GRACE_PERIOD_DAYS,
    }

    if lic:
        payload["license"] = {
            "license_id": lic.license_id,
            "customer_name": lic.customer_name,
            "customer_email": lic.customer_email,
            "tier": lic.tier,
            "issued_at": lic.issued_at.isoformat(),
            "expiry": lic.expiry.isoformat(),
            "days_until_expiry": lic.days_until_expiry(),
            "is_in_grace_period": lic.is_in_grace_period(),
            "max_companies": lic.max_companies,
            "max_users": lic.max_users,
            "features": sorted(lic.features),
        }
    elif trial_started:
        from datetime import datetime, timezone, timedelta
        try:
            started = datetime.fromisoformat(trial_started)
            end = started + timedelta(days=TRIAL_DURATION_DAYS)
            now = datetime.now(timezone.utc)
            payload["trial"] = {
                "started_at": started.isoformat(),
                "expires_at": end.isoformat(),
                "days_left": max(0, (end - now).days),
            }
        except Exception:
            payload["trial"] = {"started_at": trial_started}

    return Response(payload)


@api_view(["POST"])
def activate_license_view(request):
    """Activate a license from an uploaded file or JSON payload."""

    import json as _json
    from pathlib import Path
    import tempfile

    license_file = request.FILES.get("file")
    license_path = request.data.get("path")

    try:
        if license_file:
            # Save uploaded file to temp location
            with tempfile.NamedTemporaryFile(
                mode="wb", suffix=".lic", delete=False
            ) as tmp:
                for chunk in license_file.chunks():
                    tmp.write(license_file)
                tmp_path = tmp.name
            lic = activate_license(tmp_path)
            Path(tmp_path).unlink(missing_ok=True)
        elif license_path:
            lic = activate_license(license_path)
        else:
            return Response(
                {"detail": "Provide 'file' (upload) or 'path' (local file path)"},
                status=400,
            )
    except LicenseError as exc:
        return Response({"detail": str(exc)}, status=400)

    return Response({
        "activated": True,
        "license_id": lic.license_id,
        "tier": lic.tier,
        "customer_name": lic.customer_name,
        "expiry": lic.expiry.isoformat(),
        "days_until_expiry": lic.days_until_expiry(),
        "features": sorted(lic.features),
    })


@api_view(["POST"])
def start_trial_view(request):
    """Start the 14-day Pro trial."""

    from core.exceptions import TrialAlreadyUsedError
    try:
        ts = start_trial()
    except TrialAlreadyUsedError as exc:
        return Response({"detail": str(exc)}, status=400)

    from datetime import datetime, timedelta, timezone
    started = datetime.fromisoformat(ts)
    end = started + timedelta(days=TRIAL_DURATION_DAYS)
    return Response({
        "started": True,
        "tier": "trial",
        "started_at": started.isoformat(),
        "expires_at": end.isoformat(),
        "duration_days": TRIAL_DURATION_DAYS,
    })


@api_view(["POST"])
def deactivate_license_view(request):
    deactivate_license()
    return Response({"deactivated": True, "tier": "free"})


# ---------- Auth ----------

@api_view(["POST"])
@permission_classes([AllowAny])
@csrf_exempt
def api_login(request):
    username = request.data.get("username")
    password = request.data.get("password")
    user = authenticate(request, username=username, password=password)
    if user:
        login(request, user)
        return Response({"ok": True, "user": user.username})
    return Response({"detail": "Invalid credentials"}, status=401)


@api_view(["POST"])
def api_logout(request):
    logout(request)
    return Response({"ok": True})


# ---------- Companies ----------

@api_view(["GET", "POST"])
def companies(request):
    if request.method == "POST":
        companies_list = sync_companies()
        return Response({"synced": len(companies_list), "companies": companies_list})
    return Response({"companies": list_companies()})


@api_view(["POST"])
def select_company_view(request, company_id):
    try:
        company = select_company(company_id)
    except ValueError as exc:
        return Response({"detail": str(exc)}, status=404)
    return Response(company)


@api_view(["GET"])
def current_company(request):
    company = get_selected_company()
    if not company:
        return Response({"detail": "No company selected"}, status=400)
    return Response(company)


@api_view(["GET"])
def freshness(request):
    """Data freshness + last sync summary for the dashboard."""

    return Response(sync_service.get_data_freshness())


@api_view(["GET"])
def sync_history(request):
    limit = int(request.query_params.get("limit", 50))
    return Response({"runs": list_sync_runs(limit=limit)})


@api_view(["POST"])
def sync_masters(request):
    """Trigger a full master sync (parallel)."""

    result = sync_service.sync_all_masters(triggered_by="web")
    return Response(result, status=200)


@api_view(["POST"])
def sync_vouchers_view(request):
    """Trigger a voucher sync (defaults to incremental)."""

    date_from = _parse_date(request.data.get("from"))
    date_to = _parse_date(request.data.get("to"))
    vtype = request.data.get("type")
    result = sync_service.sync_vouchers(
        date_from=date_from, date_to=date_to,
        voucher_type=vtype, triggered_by="web",
    )
    return Response(result)


# ---------- Masters ----------

@api_view(["GET"])
def ledgers(request):
    company, err = _require_company()
    if err:
        return err
    return Response({"ledgers": list_ledgers(company["id"])})


@api_view(["GET"])
def groups(request):
    company, err = _require_company()
    if err:
        return err
    return Response({"groups": list_groups(company["id"])})


@api_view(["GET"])
def voucher_types(request):
    company, err = _require_company()
    if err:
        return err
    return Response({"voucher_types": list_voucher_types(company["id"])})


@api_view(["GET"])
def stock_items(request):
    company, err = _require_company()
    if err:
        return err
    return Response({"stock_items": list_stock_items(company["id"])})


@api_view(["GET"])
def masters(request):
    company, err = _require_company()
    if err:
        return err
    cid = company["id"]
    return Response({
        "company": company,
        "ledgers": list_ledgers(cid),
        "groups": list_groups(cid),
        "voucher_types": list_voucher_types(cid),
        "stock_groups": list_stock_groups(cid),
        "stock_items": list_stock_items(cid),
        "units": list_units(cid),
        "cost_centres": list_cost_centres(cid),
        "cost_categories": list_cost_categories(cid),
        "godowns": list_godowns(cid),
    })


# ---------- Transactions ----------

@api_view(["GET"])
def vouchers(request):
    company, err = _require_company()
    if err:
        return err
    date_from = _parse_date(request.query_params.get("from"))
    date_to = _parse_date(request.query_params.get("to"))
    vtype = request.query_params.get("type")
    rows = list_vouchers(company["id"], date_from, date_to, vtype)
    return Response({"count": len(rows), "vouchers": rows})


# ---------- Reports ----------

@api_view(["GET"])
def trial_balance(request):
    data, err = _gate_call(
        report_service.trial_balance,
        request.query_params.get("from"),
        request.query_params.get("to"),
    )
    return err if err else Response(data)


@api_view(["GET"])
def profit_loss(request):
    data, err = _gate_call(
        report_service.profit_loss,
        request.query_params.get("from"),
        request.query_params.get("to"),
    )
    return err if err else Response(data)


@api_view(["GET"])
def balance_sheet(request):
    data, err = _gate_call(
        report_service.balance_sheet,
        request.query_params.get("as_on"),
    )
    return err if err else Response(data)


@api_view(["GET"])
def day_book(request):
    date_from = request.query_params.get("from")
    date_to = request.query_params.get("to")
    if not (date_from and date_to):
        return Response({"detail": "from and to required"}, status=400)
    data, err = _gate_call(report_service.day_book, date_from, date_to)
    return err if err else Response(data)


@api_view(["GET"])
def ledger_statement(request, ledger_name):
    date_from = request.query_params.get("from")
    date_to = request.query_params.get("to")
    if not (date_from and date_to):
        return Response({"detail": "from and to required"}, status=400)
    data, err = _gate_call(
        report_service.ledger_statement,
        ledger_name, date_from, date_to,
    )
    if err:
        return err
    return Response(data)


@api_view(["GET"])
def gst_summary(request):
    data, err = _gate_call(
        report_service.gst_summary,
        request.query_params.get("from"),
        request.query_params.get("to"),
    )
    return err if err else Response(data)


@api_view(["GET"])
def gstr1(request):
    data, err = _gate_call(
        report_service.gstr1,
        request.query_params.get("from"),
        request.query_params.get("to"),
    )
    return err if err else Response(data)


@api_view(["GET"])
def gstr3b(request):
    data, err = _gate_call(
        report_service.gstr3b,
        request.query_params.get("from"),
        request.query_params.get("to"),
    )
    return err if err else Response(data)


@api_view(["GET"])
def aging(request):
    as_on = request.query_params.get("as_on")
    party_type = request.query_params.get("party_type", "both")
    data, err = _gate_call(
        report_service.aging_report, as_on, party_type=party_type,
    )
    return err if err else Response(data)


@api_view(["GET"])
def bank_reconciliation(request):
    data, err = _gate_call(
        report_service.bank_reconciliation,
        request.query_params.get("as_on"),
    )
    return err if err else Response(data)


@api_view(["GET"])
def reconcile(request):
    data, err = _gate_call(report_service.reconcile)
    return err if err else Response(data)


# ---------- Excel exports ----------

@api_view(["GET"])
def export_excel(request, report_type):
    """Download an .xlsx export of a report.

    Pass query params: from, to, as_on, ledger, party_type as
    relevant for the chosen report_type.
    """

    params = {
        "date_from_obj": _parse_date(request.query_params.get("from")),
        "date_to_obj": _parse_date(request.query_params.get("to")),
        "as_on_obj": _parse_date(request.query_params.get("as_on")),
        "ledger_name": request.query_params.get("ledger"),
        "party_type": request.query_params.get("party_type", "both"),
    }
    data, err = _gate_call(report_service.export_excel, report_type, params)
    if err:
        return err

    filename = f"{report_type}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.xlsx"
    response = HttpResponse(
        data,
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response


# ---------- Connection profiles ----------

@api_view(["GET", "POST"])
def profiles(request):
    if request.method == "POST":
        data = request.data
        if not data.get("name") or not data.get("host"):
            return Response({"detail": "name and host required"}, status=400)
        profile = save_profile(
            name=data["name"],
            host=data["host"],
            port=data.get("port", 9000),
            active=data.get("active", False),
        )
        return Response(profile, status=201)
    return Response({"profiles": list_profiles()})


@api_view(["DELETE"])
def profile_detail(request, name):
    delete_profile(name)
    return Response({"deleted": name})


@api_view(["GET"])
def active_profile(request):
    return Response(get_active_profile() or {})


# ============================================================================
# Tier A + B API endpoints
# ============================================================================

def _gate(fn, *args, **kwargs):
    """Call a gated service function. Returns (data, None) or (None, Response)."""
    try:
        return fn(*args, **kwargs), None
    except FeatureNotLicensedError as exc:
        return None, Response({
            "detail": str(exc), "feature": exc.feature,
            "required_tier": exc.required_tier, "current_tier": exc.current_tier,
        }, status=status.HTTP_403_FORBIDDEN)


# ---------- Reports: Tier A ----------

@api_view(["GET"])
def cheque_banks(request):
    """List supported bank cheque layouts."""
    from reports.cheque_printing import list_supported_banks
    return Response({"banks": list_supported_banks()})


@api_view(["POST"])
def cheque_print(request):
    """Generate cheque PDF for a Payment voucher."""
    from core.feature_flags import check_feature
    try:
        check_feature("cheque_printing")
    except FeatureNotLicensedError as exc:
        return Response({"detail": str(exc)}, status=403)

    voucher_id = request.data.get("voucher_id")
    bank = request.data.get("bank", "standard")
    if not voucher_id:
        return Response({"detail": "voucher_id required"}, status=400)

    from reports.cheque_printing import generate_cheque_pdf
    try:
        path = generate_cheque_pdf(int(voucher_id), bank=bank)
        return Response({
            "generated": True,
            "voucher_id": int(voucher_id),
            "bank": bank,
            "file": str(path),
        })
    except (ValueError, FileNotFoundError) as exc:
        return Response({"detail": str(exc)}, status=404)


@api_view(["GET", "POST"])
def barcodes(request):
    """Generate barcodes PDF or single PNG."""
    from core.feature_flags import check_feature
    try:
        check_feature("barcode_printing")
    except FeatureNotLicensedError as exc:
        return Response({"detail": str(exc)}, status=403)

    from reports.barcode_printing import (
        generate_barcodes_pdf, generate_single_barcode,
    )
    single = request.query_params.get("single") or request.data.get("single")
    barcode_type = request.query_params.get("type", "code128")

    if single:
        path = generate_single_barcode(single, barcode_type)
        from django.http import FileResponse
        return FileResponse(open(path, "rb"), content_type="image/png")

    path = generate_barcodes_pdf(barcode_type=barcode_type)
    return Response({"file": str(path)})


@api_view(["GET"])
def price_list(request):
    """Generate item price list."""
    from core.feature_flags import check_feature
    try:
        check_feature("item_price_list")
    except FeatureNotLicensedError as exc:
        return Response({"detail": str(exc)}, status=403)

    from reports.price_list import generate_price_list
    category = request.query_params.get("category")
    include_gst = request.query_params.get("include_gst", "true") != "false"
    return Response(generate_price_list(category=category, include_gst=include_gst))


@api_view(["GET"])
def godown_transfers(request):
    """Stock transfer report."""
    data, err = _gate(
        lambda: __import__("reports.godown_transfers", fromlist=["generate_godown_transfers"]).generate_godown_transfers(
            __import__("datetime", fromlist=["date"]).date.fromisoformat(request.query_params["from"])
            if request.query_params.get("from") else None,
            __import__("datetime", fromlist=["date"]).date.fromisoformat(request.query_params["to"])
            if request.query_params.get("to") else None,
        )
    )
    return err if err else Response(data)


@api_view(["GET"])
def godown_stock(request):
    """Godown-wise stock summary."""
    from reports.godown_stock_summary import generate_godown_stock_summary
    from datetime import date as _date
    as_on = request.query_params.get("as_on")
    as_on = _date.fromisoformat(as_on) if as_on else None
    data, err = _gate(generate_godown_stock_summary, as_on)
    return err if err else Response(data)


@api_view(["POST"])
def validate_gstin(request):
    """Validate one or more GSTINs."""
    gstin = request.data.get("gstin")
    gstins = request.data.get("gstins", [])
    from core.gstin_validator import validate_gstin, validate_gstin_batch
    if gstin:
        return Response(validate_gstin(gstin))
    if gstins:
        return Response({"results": validate_gstin_batch(gstins)})
    return Response({"detail": "Provide 'gstin' or 'gstins'"}, status=400)


@api_view(["GET"])
def hsn_suggest(request):
    """Suggest HSN for an item or list all missing-HSN items."""
    from core.hsn_suggest import suggest_hsn, suggest_for_missing_items, list_hsn_master
    item = request.query_params.get("item")
    if item == "__master__":
        return Response(list_hsn_master())
    if item:
        return Response(suggest_hsn(item))
    return Response(suggest_for_missing_items())


@api_view(["GET"])
def ratio_analysis(request):
    """Financial ratio analysis."""
    from reports.ratio_analysis import generate_ratio_analysis
    from datetime import date as _date
    as_on = request.query_params.get("as_on")
    as_on = _date.fromisoformat(as_on) if as_on else None
    data, err = _gate(generate_ratio_analysis, as_on)
    return err if err else Response(data)


@api_view(["GET"])
def mis_dashboard(request):
    """MIS dashboard with KPIs."""
    from reports.mis_dashboard import generate_mis_dashboard
    from datetime import date as _date
    as_on = request.query_params.get("as_on")
    as_on = _date.fromisoformat(as_on) if as_on else None
    data, err = _gate(generate_mis_dashboard, as_on)
    return err if err else Response(data)


@api_view(["GET"])
def stock_ageing_api(request):
    """Stock ageing analysis."""
    from reports.stock_ageing import generate_stock_ageing
    from datetime import date as _date
    as_on = request.query_params.get("as_on")
    as_on = _date.fromisoformat(as_on) if as_on else None
    data, err = _gate(generate_stock_ageing, as_on)
    return err if err else Response(data)


@api_view(["GET"])
def compliance_calendar_api(request):
    """Statutory compliance calendar."""
    from reports.compliance_calendar import generate_compliance_calendar
    days = int(request.query_params.get("days_ahead", 90))
    data, err = _gate(generate_compliance_calendar, days_ahead=days)
    return err if err else Response(data)


@api_view(["GET"])
def purchase_analysis_api(request):
    """Full-year purchase analysis."""
    from services.report_service import purchase_analysis
    fy = request.query_params.get("fy")
    supplier = request.query_params.get("supplier")
    item = request.query_params.get("item")
    data, err = _gate(purchase_analysis, fy, supplier, item)
    return err if err else Response(data)


# ---------- Reports: Tier B ----------

@api_view(["GET"])
def batch_tracking(request):
    """Batch & expiry tracking report."""
    from reports.batch_tracking import generate_batch_report
    data, err = _gate(generate_batch_report)
    return err if err else Response(data)


@api_view(["GET"])
def batch_expiry_alerts(request):
    """Batches expiring soon."""
    from reports.batch_tracking import get_expiry_alerts, get_expired_batches
    days = int(request.query_params.get("days", 30))
    try:
        check_feature("batch_expiry_tracking")
    except FeatureNotLicensedError as exc:
        return Response({"detail": str(exc)}, status=403)
    return Response({
        "expiring_soon": get_expiry_alerts(days_ahead=days),
        "already_expired": get_expired_batches(),
    })


@api_view(["GET"])
def pharma_batches(request):
    """Pharma batch report."""
    from reports.pharma_batch import generate_pharma_batch_report
    data, err = _gate(generate_pharma_batch_report)
    return err if err else Response(data)


@api_view(["GET"])
def neft_rtgs(request):
    """NEFT/RTGS extraction report."""
    from reports.neft_rtgs import generate_neft_rtgs_report
    from datetime import date as _date
    df = request.query_params.get("from")
    dt = request.query_params.get("to")
    df = _date.fromisoformat(df) if df else None
    dt = _date.fromisoformat(dt) if dt else None
    data, err = _gate(generate_neft_rtgs_report, df, dt)
    return err if err else Response(data)


@api_view(["GET"])
def bill_wise_outstanding(request):
    """Bill-by-bill outstanding tracking."""
    from reports.bill_wise_outstanding import generate_bill_wise_outstanding
    from datetime import date as _date
    party_type = request.query_params.get("party_type", "debtors")
    as_on = request.query_params.get("as_on")
    as_on = _date.fromisoformat(as_on) if as_on else None
    data, err = _gate(generate_bill_wise_outstanding, party_type, as_on)
    return err if err else Response(data)


@api_view(["POST"])
def payment_reminders(request):
    """Send payment reminders (multi-channel)."""
    from services.payment_reminders import send_reminders
    channels = request.data.get("channels", ["whatsapp"])
    dry_run = request.data.get("dry_run", True)
    credit_period = int(request.data.get("credit_period", 30))
    try:
        check_feature("payment_reminders")
    except FeatureNotLicensedError as exc:
        return Response({"detail": str(exc)}, status=403)
    result = send_reminders(
        channels=channels, dry_run=dry_run,
        credit_period_days=credit_period,
    )
    return Response(result)


@api_view(["GET"])
def branch_pl(request):
    """Branch-wise P&L."""
    from reports.multi_branch import generate_branch_pl
    from datetime import date as _date
    branch = request.query_params.get("branch")
    df = request.query_params.get("from")
    dt = request.query_params.get("to")
    df = _date.fromisoformat(df) if df else None
    dt = _date.fromisoformat(dt) if dt else None
    data, err = _gate(generate_branch_pl, branch, df, dt)
    return err if err else Response(data)


@api_view(["GET"])
def branch_dashboard(request):
    """Branch performance dashboard."""
    from reports.branch_performance import generate_branch_performance_dashboard
    from datetime import date as _date
    df = request.query_params.get("from")
    dt = request.query_params.get("to")
    df = _date.fromisoformat(df) if df else None
    dt = _date.fromisoformat(dt) if dt else None
    data, err = _gate(generate_branch_performance_dashboard, df, dt)
    return err if err else Response(data)


@api_view(["GET"])
def financial_statements(request):
    """ICAI / Schedule III financial statements."""
    from reports.financial_statements import generate_icai_financial_statements
    from datetime import date as _date
    entity_type = request.query_params.get("type", "nce")
    df = request.query_params.get("from")
    dt = request.query_params.get("to")
    df = _date.fromisoformat(df) if df else None
    dt = _date.fromisoformat(dt) if dt else None
    data, err = _gate(generate_icai_financial_statements, df, dt, entity_type)
    return err if err else Response(data)


@api_view(["GET"])
def construction_projects(request):
    """Construction project report."""
    from reports.construction_project import generate_project_report
    from datetime import date as _date
    project = request.query_params.get("project")
    as_on = request.query_params.get("as_on")
    as_on = _date.fromisoformat(as_on) if as_on else None
    data, err = _gate(generate_project_report, project, as_on)
    return err if err else Response(data)


@api_view(["POST"])
def construction_project_create(request):
    """Create a construction project."""
    from reports.construction_project import create_project
    from core.company_context import get_current_company_id
    try:
        check_feature("construction_project_accounting")
    except FeatureNotLicensedError as exc:
        return Response({"detail": str(exc)}, status=403)
    pid = create_project(
        company_id=get_current_company_id(),
        project_name=request.data["name"],
        customer=request.data.get("customer"),
        location=request.data.get("location"),
        contract_value=float(request.data.get("contract_value", 0)),
    )
    return Response({"id": pid, "name": request.data["name"]}, status=201)


# ---------- Admin ----------

@api_view(["GET", "POST"])
def voucher_workflow(request):
    """Get/Set voucher approval status."""
    from core.voucher_workflow import (
        set_voucher_status, get_voucher_status,
        get_pending_approvals, get_workflow_summary,
    )

    if request.method == "GET":
        action = request.query_params.get("action", "summary")
        if action == "pending":
            return Response({"pending": get_pending_approvals()})
        if action == "summary":
            return Response(get_workflow_summary())
        return Response({"detail": "Use ?action=pending or ?action=summary"}, status=400)

    # POST: transition
    voucher_id = request.data.get("voucher_id")
    action = request.data.get("action")  # submit/approve/reject/post
    user = request.data.get("user", "api")
    note = request.data.get("note")

    if not voucher_id or not action:
        return Response({"detail": "voucher_id and action required"}, status=400)

    action_map = {
        "submit": "pending", "approve": "approved",
        "reject": "rejected", "post": "posted",
        "reset-to-draft": "draft",
    }
    new_status = action_map.get(action)
    if not new_status:
        return Response({"detail": f"Invalid action '{action}'"}, status=400)

    result = set_voucher_status(int(voucher_id), new_status, user=user, note=note)
    return Response(result)


@api_view(["GET"])
def edit_log(request):
    """View edit log entries."""
    from services.edit_log import get_field_change_history, get_edit_summary
    if request.query_params.get("summary"):
        days = int(request.query_params.get("days", 30))
        return Response({"summary": get_edit_summary(days=days)})
    entity_type = request.query_params.get("entity_type")
    field_name = request.query_params.get("field")
    limit = int(request.query_params.get("limit", 50))
    entries = get_field_change_history(
        entity_type=entity_type, field_name=field_name, limit=limit,
    )
    return Response({"entries": entries})


@api_view(["GET", "POST"])
def permissions(request):
    """Get/set user permissions."""
    from core.module_permissions import (
        get_permission_matrix, grant_permission,
        grant_default_permissions, revoke_permission, MODULES, LEVELS,
    )

    if request.method == "GET":
        return Response({
            "matrix": get_permission_matrix(),
            "modules": MODULES,
            "levels": LEVELS,
        })

    # POST: grant
    username = request.data.get("username")
    module = request.data.get("module")
    level = request.data.get("level", "view")
    role = request.data.get("role")

    if not username:
        return Response({"detail": "username required"}, status=400)

    if role:
        grant_default_permissions(username, role=role)
        return Response({"granted": True, "username": username, "role": role})

    if not module:
        return Response({"detail": "module or role required"}, status=400)

    grant_permission(username, module, level)
    return Response({
        "granted": True, "username": username, "module": module, "level": level,
    })


@api_view(["GET"])
def audit_log(request):
    """View audit log."""
    from services.audit_trail import list_audit_entries, audit_summary
    if request.query_params.get("summary"):
        days = int(request.query_params.get("days", 30))
        return Response({"summary": audit_summary(days=days)})
    action = request.query_params.get("action")
    entity_type = request.query_params.get("entity_type")
    user = request.query_params.get("user")
    limit = int(request.query_params.get("limit", 100))
    entries = list_audit_entries(
        action=action, entity_type=entity_type, user=user, limit=limit,
    )
    return Response({"entries": entries})


# ---------- Integrations ----------

@api_view(["GET", "POST"])
def amazon_sync(request):
    """Sync Amazon seller data."""
    from integrations.amazon.client import sync_orders, list_supported_marketplaces
    if request.method == "GET":
        return Response(list_supported_marketplaces())
    marketplace = request.data.get("marketplace", "IN")
    result = sync_orders(marketplace=marketplace)
    return Response(result)


@api_view(["GET", "POST"])
def pos_sync(request):
    """Sync POS daily sales."""
    from integrations.pos.client import sync_daily_sales, list_supported_providers
    if request.method == "GET":
        return Response(list_supported_providers())
    sale_date = request.data.get("date")
    provider = request.data.get("provider")
    from datetime import date as _date
    sale_date = _date.fromisoformat(sale_date) if sale_date else None
    result = sync_daily_sales(sale_date=sale_date, provider=provider)
    return Response(result)


# ---------- AI ----------

@api_view(["GET"])
def detect_duplicates(request):
    """Detect suspected duplicate vouchers."""
    from ai.duplicate_detection import detect_duplicates
    return Response(detect_duplicates())


@api_view(["GET"])
def detect_anomalies(request):
    """Detect anomalous voucher amounts."""
    from ai.anomaly_detection import detect_anomalies
    z_threshold = float(request.query_params.get("z_threshold", 3.0))
    return Response(detect_anomalies(z_threshold=z_threshold))


# ---------- Voucher locking ----------

@api_view(["POST"])
def voucher_lock(request):
    """Lock a voucher."""
    from core.voucher_locking import lock_voucher
    voucher_id = int(request.data.get("voucher_id"))
    locked_by = request.data.get("by", "api")
    result = lock_voucher(voucher_id, locked_by=locked_by)
    return Response({"locked": result, "voucher_id": voucher_id})


@api_view(["POST"])
def voucher_unlock(request):
    """Unlock a voucher."""
    from core.voucher_locking import unlock_voucher
    voucher_id = int(request.data.get("voucher_id"))
    result = unlock_voucher(voucher_id)
    return Response({"unlocked": result, "voucher_id": voucher_id})


@api_view(["GET"])
def voucher_locked_list(request):
    """List locked vouchers."""
    from core.voucher_locking import list_locked_vouchers
    return Response({"locked": list_locked_vouchers()})


@api_view(["POST"])
def voucher_lock_period(request):
    """Lock all vouchers up to a date."""
    from core.voucher_locking import lock_period
    from core.company_context import get_current_company_id
    from datetime import date as _date
    date_to = request.data.get("date_to")
    if not date_to:
        return Response({"detail": "date_to required (YYYY-MM-DD)"}, status=400)
    date_to = _date.fromisoformat(date_to)
    result = lock_period(
        get_current_company_id(),
        date_to.strftime("%Y%m%d"),
        request.data.get("by", "api"),
    )
    return Response(result)


# Customer portal API (imported from portals)
from web.portals.customer_portal import (
    api_customer_statement as api_customer_statement_portal,
    api_customer_outstanding as api_customer_outstanding_portal,
    api_list_customers as api_list_customers_portal,
)


@api_view(["GET"])
def integration_status(request):
    """Return configuration status for all integrations."""

    from integrations.whatsapp.client import get_config_status as whatsapp_status
    from integrations.razorpay.client import get_config_status as razorpay_status
    from integrations.amazon.client import get_config_status as amazon_status
    from integrations.pos.client import get_config_status as pos_status
    from compliance.einvoice import get_config_status as einvoice_status
    from compliance.eway_bill import get_config_status as ewaybill_status

    return Response({
        "whatsapp": whatsapp_status(),
        "razorpay": razorpay_status(),
        "amazon": amazon_status(),
        "pos": pos_status(),
        "einvoice": einvoice_status(),
        "eway_bill": ewaybill_status(),
    })
