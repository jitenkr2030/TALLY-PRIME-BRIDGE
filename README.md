# JTech Tally Bridge

A modular Python integration engine for TallyPrime. Reads accounting
data FROM TallyPrime AND writes vouchers/masters TO TallyPrime
via HTTP/XML protocol. Persists to SQLite, exposes REST + dashboard
interfaces, runs reporting / reconciliation logic, and integrates
with WhatsApp, Razorpay, Amazon, POS, IRP (e-invoice), NIC (e-way bill).

**Now READ-WRITE capable.** The bridge reads FROM Tally using
`TALLYREQUEST=EXPORT` and writes TO Tally using `TALLYREQUEST=CREATE`.
All write operations require user confirmation and are audit-logged.

## Version 2.0.0

- 133 features catalogued across 5 tiers
- 191 Python files, 27,000+ lines of code
- 74 REST API endpoints, 33 dashboard pages, 90+ CLI commands
- 146 tests (144 pass + 2 skip)
- Freemium licensing (Free / Trial / Pro / Business / Enterprise)

## Architecture

```
jtech-tally-bridge/
├── config/         Settings, .env, logging, connection profiles
├── core/           Connection, XML parser, balance parser, retry,
│                   sync tracker, incremental sync, licensing, feature
│                   flags, tally_writer (CREATE), gstin_validator,
│                   hsn_suggest, voucher_locking, voucher_workflow,
│                   module_permissions, plugins
├── modules/        Master readers (9) + transactions/ (voucher reader,
│                   specialized readers, recurring vouchers) + imports/
│                   (Excel import, Tally XML/JSON import)
├── services/       Service layer (sync_service, report_service),
│                   webhooks, audit_trail, edit_log, payment_reminders,
│                   scheduled_reports
├── storage/        SQLite schema (v4) + company registry + repositories/
│                   + sync_runs audit + license_state
├── reports/        30+ report modules + Excel export + cheque/barcode
├── ai/             Duplicate detection, anomaly detection, OCR scanning
├── compliance/     E-invoice (IRP API), E-way bill (NIC API),
│                   GSTR-2B import, TDS returns, GSTR-9
├── integrations/   WhatsApp, Razorpay, Amazon, POS, bank statement,
│                   Google Drive, Metabase, Power BI, SSO, Sentry
├── web/            Django backend (production-hardened)
│   ├── api/        74 REST endpoints + JWT + rate limiting + OpenAPI
│   ├── dashboard/  33 HTML pages + customer portal
│   ├── middleware/ License + Request ID middleware
│   └── settings.py JWT, CORS, HSTS, rate limiting, JSON logging
├── deploy/         Gunicorn, nginx, systemd service files
├── scheduler/      Background sync (master + transactions + recurring)
├── plugins/        Example plugin for custom reports
├── diagnostics/    Probing / inspection scripts
├── tests/          13 test files, 146 tests
├── docs/           LICENSING, CUSTOMER_ACTIVATION, FEATURE_STATUS,
│                   SECURITY_AUDIT
├── .github/        CI/CD workflows (test, lint, build)
├── Dockerfile      Multi-stage Python 3.12 production image
├── docker-compose  web + scheduler + nginx
├── main.py         CLI entry point (90+ commands)
└── manage.py       Django management entry point
```

## Phases — All Complete

| Phase | Description | Status |
|-------|-------------|--------|
| 1 | Core connector, company management, XML handling | ✅ Complete |
| 2 | Master data: 9 readers (Ledger, Group, Voucher Type, Stock Group/Item, UOM, Cost Centre/Category, Godown) | ✅ Complete |
| 3 | Transactions: Voucher reader with GST extraction + specialized readers + bulk insert + write-back | ✅ Complete |
| 4 | Accounting intelligence: 30+ reports + Excel export + AI | ✅ Complete |
| 5 | Django backend, JWT auth, rate limiting, OpenAPI, 74 endpoints, 33 pages | ✅ Complete |

## Tally Write-Back — Bridge is now READ-WRITE

The bridge can now CREATE vouchers and masters directly IN TallyPrime:

| Write-Back Scenario | CLI Command |
|---------------------|-------------|
| Single voucher → Tally | `python main.py tally-write --type Sales --number S-001 --date 2025-11-29 --party "Customer" --amount 10000` |
| Excel → Tally (1000+ vouchers) | `python main.py import-excel vouchers.xlsx --write-to-tally` |
| Bank statement → Tally receipts | `python main.py import-bank-tally statement.csv` |
| OCR bill scan → Tally voucher | `python main.py ocr-scan invoice.pdf --write-to-tally` |
| Recurring vouchers → Tally | `python main.py recurring-run` |
| Amazon orders → Tally | `python main.py amazon-sync --write-to-tally` |
| POS sales → Tally | `python main.py pos-sync --write-to-tally` |

**Safety features:**
- Dry-run mode (preview before writing)
- User confirmation (y/n prompt)
- Pre-write validation (double-entry check)
- Audit logging (every write tracked)
- Rate limiting (max 100 per batch)

## Freemium Tiers

| Tier | Price (₹/month) | Companies | Users | Key Features |
|------|-----------------|-----------|-------|--------------|
| Free | 0 | 1 | 1 (CLI) | Masters + basic reports (3 months history) |
| Trial | 0 (14 days) | 3 | 1 | All Pro features, no card required |
| Pro | 499 | 3 | 1 | Day book, aging, Excel, bank recon, write-back, OCR |
| Business | 1,499 | 10 | 5 | GSTR-1/3B, cost-centre P&L, cash flow, WhatsApp, Razorpay |
| Enterprise | 4,999+ | Unlimited | Unlimited | E-invoice, e-way bill, TDS, GSTR-9, RBAC, audit trail, plugins |

## Setup

1. **Install dependencies**

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. **Configure `.env`**

   ```bash
   cp .env.example .env
   # Edit: TALLY_HOST, TALLY_PORT, TALLY_PROFILE
   ```

3. **Generate RSA keypair (for licensing)**

   ```bash
   python scripts/generate_keypair.py
   ```

4. **Activate license or start trial**

   ```bash
   python main.py start-trial          # 14-day Pro trial
   python main.py activate-license path/to/license.lic
   ```

5. **Sync from TallyPrime**

   ```bash
   python main.py sync-companies
   python main.py list-companies
   python main.py select-company 1
   python main.py read-all-masters
   python main.py read-vouchers --from 2024-04-01 --to 2025-03-31
   ```

## CLI Usage

```bash
# Company management
python main.py sync-companies
python main.py list-companies
python main.py select-company 1

# Read masters
python main.py read-all-masters

# Read vouchers
python main.py read-vouchers --from 2024-04-01 --to 2025-03-31

# Reports (30+ available)
python main.py trial-balance
python main.py profit-loss
python main.py balance-sheet
python main.py mis-dashboard
python main.py ratio-analysis
python main.py purchase-analysis --fy 2024-25
python main.py gstr1 --from 2024-04-01 --to 2025-03-31
python main.py aging --as-on 2025-03-31
python main.py reconcile

# Excel export (any report)
python main.py export-excel trial-balance --out tb.xlsx

# Write to Tally
python main.py tally-write --type Sales --number S-001 --date 2025-11-29 --party "Customer" --amount 10000
python main.py import-excel vouchers.xlsx --write-to-tally
python main.py ocr-scan invoice.pdf --write-to-tally

# Integrations
python main.py amazon-sync --write-to-tally
python main.py pos-sync --write-to-tally

# License
python main.py license-info
python main.py start-trial

# Admin
python main.py voucher-workflow 5 submit
python main.py grant-role alice --role accountant
python main.py audit-log
```

## Web / API Usage

```bash
# Setup Django
DJANGO_DEBUG=True python manage.py migrate
DJANGO_DEBUG=True python manage.py createsuperuser
python main.py runserver
```

Visit:
- `http://localhost:8000/` — Dashboard (login required)
- `http://localhost:8000/api/docs/` — Swagger UI (interactive API docs)
- `http://localhost:8000/api/redoc/` — ReDoc
- `http://localhost:8000/api/health/` — Health check
- `http://localhost:8000/portal/` — Customer portal
- `http://localhost:8000/license/` — License management

### JWT Authentication

```bash
# Get token
curl -X POST http://localhost:8000/api/auth/token/ \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "..."}'

# Use token
curl -H "Authorization: Bearer <token>" http://localhost:8000/api/reports/mis-dashboard/
```

### Rate Limiting
- Anonymous: 60 requests/hour
- Authenticated: 1,000 requests/hour
- Enterprise: 10,000 requests/hour

## Integrations (Add Credentials to Activate)

| Integration | Env Variables | Setup Instructions |
|-------------|---------------|-------------------|
| OCR Bill Scanning | None needed | Uses pdfplumber + tesseract (auto) |
| E-invoice (IRP) | `IRP_CLIENT_ID`, `IRP_CLIENT_SECRET`, `IRP_GSTIN`, `IRP_USERNAME`, `IRP_PASSWORD` | Register at einvoice1.gst.gov.in |
| E-way Bill (NIC) | `EWB_USERNAME`, `EWB_PASSWORD`, `EWB_GSTIN` | Register at ewaybill1.gst.gov.in |
| WhatsApp | `WHATSAPP_PHONE_NUMBER_ID`, `WHATSAPP_ACCESS_TOKEN` | business.whatsapp.com |
| Razorpay | `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET` | dashboard.razorpay.com |
| Amazon | `AMAZON_LWA_CLIENT_ID`, `AMAZON_LWA_CLIENT_SECRET`, `AMAZON_REFRESH_TOKEN` | sellercentral.amazon.com |
| POS | `POS_PROVIDER`, `POS_API_KEY`, `POS_STORE_ID` | Your POS provider |

Check status: `curl http://localhost:8000/api/integrations/status/`

## Docker Deployment

```bash
cp .env.prod.example .env.prod
# Edit: DJANGO_SECRET_KEY, TALLY_HOST
docker compose up -d --build
docker compose exec web python manage.py migrate
docker compose exec web python manage.py createsuperuser
# Visit https://your-host/
```

For systemd (without Docker):
```bash
sudo cp deploy/jtech-tally-bridge.service /etc/systemd/system/
sudo cp deploy/jtech-scheduler.service /etc/systemd/system/
sudo systemctl enable --now jtech-tally-bridge jtech-scheduler
```

## Testing

```bash
# Run all tests
python -m unittest discover tests -v

# Run with coverage
pip install pytest pytest-cov
python -m pytest tests/ --cov=. --cov-report=term-missing

# End-to-end smoke test
python scripts/smoke_test.py

# Django system check
DJANGO_DEBUG=True python manage.py check
```

## CI/CD

GitHub Actions workflows:
- `.github/workflows/test.yml` — Python 3.12 + 3.13 matrix, tests + coverage
- `.github/workflows/lint.yml` — black, isort, flake8, mypy
- `.github/workflows/build.yml` — Docker image build + push

Pre-commit hooks: `.pre-commit-config.yaml`

## Security

- JWT authentication (access + refresh tokens)
- API rate limiting (3 tiers)
- CORS whitelist
- HSTS, SECURE_SSL_REDIRECT, X-Frame DENY
- Session security (1hr timeout, HttpOnly, SameSite)
- SQL injection prevention (all parameterized)
- Audit trail + field-level edit log
- See [docs/SECURITY_AUDIT.md](docs/SECURITY_AUDIT.md) for full report

## Documentation

- [docs/LICENSING.md](docs/LICENSING.md) — License management for developers
- [docs/CUSTOMER_ACTIVATION.md](docs/CUSTOMER_ACTIVATION.md) — Customer activation guide
- [docs/FEATURE_STATUS.md](docs/FEATURE_STATUS.md) — Complete 133-feature catalog
- [docs/SECURITY_AUDIT.md](docs/SECURITY_AUDIT.md) — 14-category security audit

## Important Notes

1. **Tally XML field verification:** Reader modules use standard Tally
   XML conventions. If a field name differs in your Tally version,
   run the matching probe in `diagnostics/` first.

2. **Write-back safety:** All CREATE operations validate first, ask
   confirmation, and log to audit trail. Use `--dry-run` to preview.

3. **OCR requires Tesseract:** Install with `apt install tesseract-ocr`
   on Linux. PDF extraction uses pdfplumber (no system deps).

4. **Licensing:** Private key (`keys/private_key.pem`) must NEVER be
   committed. Use `scripts/issue_license.py` to generate customer licenses.

5. **Data privacy:** SQLite DB and export files are in `.gitignore`.
   Never commit actual accounting data.
