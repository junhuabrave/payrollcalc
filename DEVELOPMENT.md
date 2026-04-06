# PayrollCalc — Developer Guide

> Last updated: 2026-04-05

---

## Table of Contents

1. [What This App Does](#what-this-app-does)
2. [Tech Stack](#tech-stack)
3. [Project Structure](#project-structure)
4. [Prerequisites](#prerequisites)
5. [First-Time Setup](#first-time-setup)
6. [Daily Podman Commands](#daily-podman-commands)
7. [Database Migrations](#database-migrations)
8. [Seed Data](#seed-data)
9. [Running Tests](#running-tests)
10. [API Overview](#api-overview)
11. [Payroll Engine Logic](#payroll-engine-logic)
12. [Spreadsheet Upload & Template Download](#spreadsheet-upload--template-download)
13. [Known Issues & Workarounds](#known-issues--workarounds)
14. [What Was Built (Phase Log)](#what-was-built-phase-log)

---

## What This App Does

A multi-company UK payroll system built for a London retail chain (5 shops, scaling to 20).

Key features:
- **Full-time employees**: fixed monthly salary based on 162.85 standard hours; proportional reduction if under-hours; overtime at UK minimum wage
- **Managers**: same as full-time + tiered revenue bonus (configurable thresholds per shop)
- **Part-time employees**: hourly rate (custom rate, or defaults to UK minimum wage)
- **Annual leave**: 28 days statutory UK entitlement, settled every 12 months (anchored to hire anniversary) or on leaving
- **Pay advances**: tracked and deducted from future payroll runs
- **Spreadsheet upload**: Excel/CSV upload with preview and validation before committing
- **Template download**: pre-filled Excel template for each payroll period
- **Export**: download final payroll run as formatted Excel

---

## Tech Stack

| Layer     | Technology                                  |
|-----------|---------------------------------------------|
| Backend   | Python 3.12 + FastAPI (async)               |
| ORM       | SQLAlchemy 2.0 (async) + Alembic            |
| Database  | PostgreSQL 16                               |
| Frontend  | React 18 + TypeScript + Vite                |
| Styling   | Tailwind CSS                                |
| Data      | TanStack Query (React Query v5)             |
| Container | Podman + podman-compose                     |
| Testing   | pytest + pytest-asyncio (backend), Vitest (frontend) |

---

## Project Structure

```
payrollcalc/
├── docker-compose.yml          ← podman-compose uses this file
├── DEVELOPMENT.md              ← this file
├── backend/
│   ├── Dockerfile
│   ├── pyproject.toml
│   ├── alembic.ini             ← script_location = migrations
│   ├── seed.py                 ← seed script (run once after migrations)
│   ├── migrations/             ← Alembic migrations (NOT named "alembic" — see Known Issues)
│   │   ├── env.py
│   │   └── versions/
│   │       └── 0001_initial.py
│   ├── app/
│   │   ├── main.py             ← FastAPI app factory, CORS, all routers registered
│   │   ├── config.py           ← pydantic-settings, reads from .env
│   │   ├── database.py         ← async engine + session factory
│   │   ├── deps.py             ← get_db() dependency
│   │   ├── models/             ← SQLAlchemy ORM models
│   │   │   ├── company.py      ← Company, Shop
│   │   │   ├── employee.py     ← Employee, EmployeeShopHistory
│   │   │   ├── payroll.py      ← PayrollPeriod, PayrollRecord
│   │   │   ├── leave.py        ← AnnualLeaveBalance, AnnualLeaveTransaction
│   │   │   ├── advance.py      ← PayAdvance, AdvanceRepayment
│   │   │   └── config.py       ← MinimumWageRate, RevenueBonusThreshold, StandardHoursConfig
│   │   ├── schemas/            ← Pydantic v2 request/response schemas
│   │   ├── routers/            ← FastAPI route handlers (one file per domain)
│   │   └── services/
│   │       ├── payroll_engine.py    ← Pure calculation functions (Decimal arithmetic)
│   │       ├── leave_service.py     ← Leave balance + settlement
│   │       ├── upload_service.py    ← Excel/CSV parsing + validation
│   │       └── export_service.py    ← Excel export (openpyxl)
│   └── tests/
│       ├── conftest.py              ← SQLite in-memory test DB, fixtures
│       ├── unit/
│       │   ├── test_payroll_engine.py   ← 30+ boundary test cases
│       │   └── test_leave_service.py
│       └── integration/
│           ├── test_employees_api.py
│           ├── test_payroll_api.py
│           ├── test_upload_api.py
│           └── test_leave_api.py
└── frontend/
    ├── Dockerfile
    ├── package.json
    ├── vite.config.ts
    ├── src/
    │   ├── api/                ← axios client + per-domain API functions
    │   ├── types/index.ts      ← TypeScript interfaces mirroring backend schemas
    │   ├── pages/              ← 8 page components (React Router)
    │   ├── components/         ← Reusable components (layout, payroll, employees, upload, shared)
    │   └── hooks/              ← usePayroll, useEmployees, useLeave
    └── tests/
        ├── unit/
        └── integration/
```

---

## Prerequisites

Install these before starting:

```bash
# macOS (Homebrew)
brew install podman podman-compose

# Start the Podman VM (once per machine)
podman machine init
podman machine start
```

Verify everything is working:

```bash
podman --version        # e.g. podman version 5.x
podman-compose --version
```

> **PATH note**: If you get `FileNotFoundError: No such file or directory: 'podman'` when running `podman-compose`, your shell's PATH is missing `/opt/homebrew/bin`. Prefix all commands with:
> ```bash
> PATH=/opt/homebrew/bin:$PATH podman-compose ...
> ```
> Or add this to your `~/.zshrc`:
> ```bash
> export PATH="/opt/homebrew/bin:$PATH"
> ```

---

## First-Time Setup

From the repo root (`payrollcalc/`):

### 1. Build and start all containers

```bash
PATH=/opt/homebrew/bin:$PATH podman-compose up --build -d
```

This starts three containers:
- `payrollcalc_db_1` — PostgreSQL 16 on port 5432
- `payrollcalc_backend_1` — FastAPI on port 8000
- `payrollcalc_frontend_1` — Vite dev server on port 5173

### 2. Run database migrations

```bash
PATH=/opt/homebrew/bin:$PATH podman-compose exec backend alembic upgrade head
```

This creates all 13 tables in the database.

### 3. Seed initial data

```bash
PATH=/opt/homebrew/bin:$PATH podman-compose exec backend python seed.py
```

This creates:
- 1 company: "My Retail Ltd"
- 5 London shops
- UK minimum wage history:
  - £12.00/hr from 2024-04-01
  - £12.21/hr from 2025-04-01
  - £12.21/hr from 2026-04-01
- Standard hours config: 162.85 hrs/month, 28 annual leave days

### 4. Open the app

- Frontend: http://localhost:5173
- API docs (Swagger): http://localhost:8000/docs
- Health check: http://localhost:8000/health

---

## Daily Podman Commands

All commands should be run from the `payrollcalc/` root directory.

### Start everything

```bash
PATH=/opt/homebrew/bin:$PATH podman-compose up -d
```

> Omit `-d` to run in the foreground and see all logs.

### Stop everything (containers paused, data preserved)

```bash
PATH=/opt/homebrew/bin:$PATH podman-compose stop
```

### Stop and remove containers (data preserved in volume)

```bash
PATH=/opt/homebrew/bin:$PATH podman-compose down
```

### Stop and remove containers + wipe the database

```bash
PATH=/opt/homebrew/bin:$PATH podman-compose down -v
```

> ⚠️ This deletes the `postgres_data` volume. You'll need to re-run migrations and seed after this.

### View logs

```bash
# All services
PATH=/opt/homebrew/bin:$PATH podman-compose logs -f

# Backend only
PATH=/opt/homebrew/bin:$PATH podman-compose logs -f backend

# Frontend only
PATH=/opt/homebrew/bin:$PATH podman-compose logs -f frontend
```

### Restart a single service

```bash
# Restart backend (needed after code changes — see Known Issues)
PATH=/opt/homebrew/bin:$PATH podman-compose restart backend

# Or using podman directly (faster)
podman restart payrollcalc_backend_1
```

### Rebuild after changing Dockerfile or pyproject.toml

```bash
PATH=/opt/homebrew/bin:$PATH podman-compose up --build -d backend
```

> You must rebuild (not just restart) if you add/remove Python dependencies.

### Open a shell inside a container

```bash
# Backend shell
PATH=/opt/homebrew/bin:$PATH podman-compose exec backend bash

# Database psql shell
PATH=/opt/homebrew/bin:$PATH podman-compose exec db psql -U payroll -d payrollcalc
```

### Check container status

```bash
podman ps
# or
PATH=/opt/homebrew/bin:$PATH podman-compose ps
```

---

## Database Migrations

Alembic manages schema migrations. The config file is `backend/alembic.ini`.

> **Important**: The migrations directory is called `migrations/` (not `alembic/`). See [Known Issues](#known-issues--workarounds).

### Apply all pending migrations

```bash
PATH=/opt/homebrew/bin:$PATH podman-compose exec backend alembic upgrade head
```

### Check current migration version

```bash
PATH=/opt/homebrew/bin:$PATH podman-compose exec backend alembic current
```

### View migration history

```bash
PATH=/opt/homebrew/bin:$PATH podman-compose exec backend alembic history
```

### Create a new migration (after changing models)

```bash
PATH=/opt/homebrew/bin:$PATH podman-compose exec backend alembic revision --autogenerate -m "describe_your_change"
```

Review the generated file in `backend/migrations/versions/` before applying it.

### Roll back one migration

```bash
PATH=/opt/hambrew/bin:$PATH podman-compose exec backend alembic downgrade -1
```

---

## Seed Data

The seed script (`backend/seed.py`) is idempotent — it checks for existing data before inserting.

```bash
PATH=/opt/homebrew/bin:$PATH podman-compose exec backend python seed.py
```

To add more employees or companies, edit `seed.py` or use the API/frontend directly.

---

## Running Tests

Tests run inside the backend container using an **SQLite in-memory database** (no PostgreSQL needed for tests).

```bash
# Run all tests
PATH=/opt/homebrew/bin:$PATH podman-compose exec backend pytest

# Run only unit tests
PATH=/opt/homebrew/bin:$PATH podman-compose exec backend pytest tests/unit/

# Run only integration tests
PATH=/opt/homebrew/bin:$PATH podman-compose exec backend pytest tests/integration/

# Run with verbose output
PATH=/opt/homebrew/bin:$PATH podman-compose exec backend pytest -v

# Run a specific test file
PATH=/opt/homebrew/bin:$PATH podman-compose exec backend pytest tests/unit/test_payroll_engine.py
```

---

## API Overview

Base URL: `http://localhost:8000/api/v1`

Full interactive docs: http://localhost:8000/docs

| Domain             | Key Endpoints                                                     |
|--------------------|-------------------------------------------------------------------|
| **Companies**      | `GET/POST /companies`, `GET/PATCH /companies/{id}`               |
| **Shops**          | `GET /companies/{id}/shops`, `POST/PATCH /shops/{id}`            |
| **Employees**      | `GET/POST /companies/{id}/employees`, `GET/PATCH /employees/{id}`, `POST /employees/{id}/offboard` |
| **Advances**       | `GET/POST /employees/{id}/advances`, `PATCH /advances/{id}`      |
| **Payroll**        | `GET/POST /companies/{id}/payroll-periods`, `POST /payroll-periods/{id}/calculate`, `GET /payroll-periods/{id}/export` |
| **Upload**         | `POST /payroll-periods/{id}/upload` (preview), `POST /payroll-periods/{id}/upload/commit`, `GET /payroll-periods/{id}/upload/template` |
| **Annual Leave**   | `GET /employees/{id}/leave-balances`, `POST /employees/{id}/leave-transactions`, `POST /employees/{id}/leave-settlement` |
| **Config**         | `GET /companies/{id}/config`, `POST /companies/{id}/config/minimum-wage`, `GET/POST /companies/{id}/config/bonus-thresholds` |

---

## Payroll Engine Logic

All monetary values use Python `Decimal`. No `float` in any financial calculation.

### Standard hours
162.85 hours/month (configurable in `standard_hours_config` table).

### Full-time pay (`calc_fulltime_pay`)
```
if hours_worked >= 162.85:
    base_pay = monthly_salary
    overtime_pay = (hours_worked - 162.85) × min_wage_rate
else:
    base_pay = monthly_salary × (hours_worked / 162.85)
    underhours_deduction = monthly_salary - base_pay
```

### Manager revenue bonus (`calc_revenue_bonus`)
Revenue thresholds are stored in the `revenue_bonus_thresholds` table (one row per tier per company/shop).
The engine picks the highest tier where `shop_revenue > threshold` (strictly greater than, not ≥).

Example: Tiers = [(£50,000 → £500 bonus), (£100,000 → £1,000 bonus)]
- Revenue £49,999 → bonus £0
- Revenue £50,000 → bonus £0 (not strictly greater)
- Revenue £50,001 → bonus £500
- Revenue £100,001 → bonus £1,000

### Part-time pay (`calc_parttime_pay`)
```
rate = employee.hourly_rate  (or min_wage if hourly_rate is NULL)
base_pay = hours_worked × rate
```

### Leave settlement (`calc_leave_settlement`)
```
hourly_rate = monthly_salary / 162.85
daily_rate  = hourly_rate × 8
settlement  = days_remaining × daily_rate
```
Positive = payout to employee; negative = deduction from employee.

### Final month (leaving employee)
1. Prorate salary: `monthly_salary × days_worked / days_in_month`
2. Prorate standard hours: `162.85 × days_worked / days_in_month`
3. Apply full-time pay logic with prorated values
4. Add revenue bonus (managers only)
5. Add full leave settlement on remaining balance
6. Deduct any outstanding advances

### Minimum wage lookup
The `minimum_wage_rates` table holds dated rows. The engine queries: `effective_from <= pay_date` and picks the most recent row. Falls back to a global row (`company_id IS NULL`) if no company-specific rate is found.

---

## Spreadsheet Upload & Template Download

### Downloading the template

In the PayrollRun page, click **"Download Template"** next to the upload zone. This calls:

```
GET /api/v1/payroll-periods/{id}/upload/template
```

The template is a pre-filled `.xlsx` file containing:
- **Row 1**: Instruction banner explaining how to fill the sheet
- **Row 2**: Column headers
- **Row 3**: Sub-header notes (e.g. "Required — do not edit")
- **Rows 4+**: One row per active employee (sorted by last name, first name)

Cell colour coding:
| Colour | Meaning |
|--------|---------|
| 🟡 Yellow | Required input (`hours_worked`) |
| 🟢 Green | Required for managers (`shop_revenue`) |
| ⬜ Grey | Read-only — do not edit (`employee_code`, `employee_name`, `employee_type`, and `shop_revenue` for non-managers) |

Rows freeze at A4 so headers stay visible while scrolling.

### Uploading the filled template

Drop the file into the upload zone (or click to browse). The file is sent to:

```
POST /api/v1/payroll-periods/{id}/upload
```

A **preview table** is shown before anything is saved. Each row displays:
- Row number, employee code, employee name, hours, revenue
- Any validation errors (red) or warnings (yellow)

Validation rules:
- `employee_code` must exist in the company
- `hours_worked` must be numeric and ≥ 0
- No duplicate employee codes in the file
- Missing `shop_revenue` for a MANAGER is a **warning** (not an error)

Click **"Confirm & Save"** to commit (only available when there are zero errors):

```
POST /api/v1/payroll-periods/{id}/upload/commit
```

---

## Known Issues & Workarounds

### 1. uvicorn `--reload` does not trigger after backend code changes

**Symptom**: You edit a Python file in `backend/app/`, save it, but the FastAPI server does not reload. New routes or changes are not picked up.

**Root cause**: uvicorn's `--reload` uses filesystem watch events (`inotify` on Linux, `FSEvents` on macOS). When files are edited on the macOS host and the container runs inside a Podman VM (Apple Hypervisor), filesystem change events are not reliably forwarded through the virtualisation layer. The container never sees the inotify event.

**Workaround — manually restart the backend container after every backend code change**:

```bash
# Option 1: via podman directly (fastest)
podman restart payrollcalc_backend_1

# Option 2: via podman-compose
PATH=/opt/homebrew/bin:$PATH podman-compose restart backend
```

> You don't need to rebuild the image — just restarting the container is enough, because the source code is volume-mounted at `/app`.

**Possible permanent fix** (not yet applied): Switch uvicorn to polling-based reload, which doesn't rely on filesystem events:

```yaml
# docker-compose.yml — replace the backend command with:
command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload --reload-delay 2
```

Then inside the container, install `watchfiles`:
```bash
pip install watchfiles
```

This uses polling instead of native FS events and works more reliably in VMs.

---

### 2. `Cannot import 'setuptools.backends.legacy'` during image build

**Symptom**:
```
pip._vendor.pyproject_hooks._impl.BackendUnavailable: Cannot import 'setuptools.backends.legacy'
```

**Root cause**: The `pyproject.toml` originally specified `build-backend = "setuptools.backends.legacy:build"`, which is only available in newer versions of setuptools and conflicts with how `pip install` triggers the build backend inside the container.

**Fix applied**: Changed `pyproject.toml` to use the universally-compatible build backend:
```toml
[build-system]
requires = ["setuptools>=68", "wheel"]
build-backend = "setuptools.build_meta"
```

---

### 3. `ModuleNotFoundError: No module named 'alembic.config'`

**Symptom**: Alembic commands fail with module not found, even though alembic is installed.

**Root cause**: The volume mount `./backend:/app` puts all of `backend/` on Python's module search path. The original Alembic directory was named `backend/alembic/`, which **shadowed** the installed `alembic` package — Python found our local `alembic/` directory first and couldn't import `alembic.config` from it.

**Fix applied**: Renamed `backend/alembic/` → `backend/migrations/` and updated `alembic.ini`:
```ini
[alembic]
script_location = migrations
```

> **Rule for new developers**: Never name a local directory the same as an installed Python package (e.g. don't create `fastapi/`, `sqlalchemy/`, `pydantic/` directories).

---

### 4. `podman-compose` can't find the `podman` binary

**Symptom**:
```
FileNotFoundError: [Errno 2] No such file or directory: 'podman'
```

**Root cause**: `podman-compose` spawns a subprocess to call `podman`, but the subprocess inherits a restricted PATH that doesn't include `/opt/homebrew/bin`.

**Workaround**: Prefix every `podman-compose` command with `PATH=/opt/homebrew/bin:$PATH`.

**Permanent fix**: Add to your `~/.zshrc` (or `~/.bash_profile`):
```bash
export PATH="/opt/homebrew/bin:$PATH"
```
Then `source ~/.zshrc` and the prefix is no longer needed.

---

## What Was Built (Phase Log)

### Phase 1 — Foundation
- `docker-compose.yml` with PostgreSQL, backend, frontend services
- FastAPI app skeleton with `/health` endpoint, CORS configured
- SQLAlchemy async models for all 13 tables
- Alembic initial migration (`0001_initial.py`) creating all tables with indexes
- Seed script (company, shops, min wage rates, standard hours config)
- Vite + React 18 + TypeScript + Tailwind scaffold with sidebar layout and React Router

### Phase 2 — Employee Management
- Employee CRUD APIs (list, create, get, update)
- Employee offboarding endpoint (`POST /employees/{id}/offboard`)
- Frontend: Employees page with filterable table, EmployeeForm modal (onboard/edit)
- Settings page: minimum wage rate history

### Phase 3 — Payroll Engine
- `payroll_engine.py`: `calc_fulltime_pay`, `calc_revenue_bonus`, `calc_parttime_pay`, `calc_leave_settlement`, `calc_final_month`, `calculate_record` (orchestrator)
- 30+ unit tests covering all boundary cases (zero hours, overtime, under-hours, bonus tiers at/above/below thresholds, final month prorating, advance deductions, min wage date lookups)
- Payroll period and record APIs
- `POST /payroll-periods/{id}/calculate` — runs engine for all non-manually-edited records
- Manual override endpoint (`PUT /payroll-periods/{id}/records/{eid}`)

### Phase 4 — Payroll UI
- PayrollRun page: editable PayrollTable, Calculate All button, status advance buttons (Submit / Approve / Lock)
- PayrollSummary totals bar
- MonthPicker, StatusBadge shared components
- Period status machine enforced on both frontend and backend (DRAFT → SUBMITTED → APPROVED → LOCKED)

### Phase 5 — Upload & Export
- `upload_service.py`: Excel/CSV parsing with `openpyxl`, validation (unknown codes, negative hours, duplicates)
- Upload preview API: returns parsed rows with per-row errors and warnings before any DB write
- Commit API: applies validated rows to the database
- `export_service.py`: exports payroll period to formatted `.xlsx` with totals
- `GET /payroll-periods/{id}/upload/template`: generates pre-filled Excel template per period with colour-coded input cells, instruction banner, legend, frozen header rows
- SpreadsheetUploader component: drag-and-drop zone, preview table, error display, Confirm/Cancel flow, **Download Template** link

### Phase 6 — Annual Leave & Advances
- Leave balance creation on employee onboarding (anchored to hire anniversary)
- Leave transaction recording (TAKEN, SETTLEMENT_PAYOUT, SETTLEMENT_DEDUCTION, MANUAL)
- `leave_service.py`: `get_leave_year_start()` (handles Feb 29 edge case), `settle_annual_leave()`
- Pay advances CRUD
- Advance deduction wired into payroll engine
- Employee detail page: Leave tab + Advances tab
