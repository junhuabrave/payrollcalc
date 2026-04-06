# PayrollCalc — Session Notes

> Session date: 2026-04-05
> Repo: https://github.com/junhuabrave/payrollcalc

---

## What Was Built This Session

### 1. Full-Stack Scaffold
- **Backend**: Python 3.12 + FastAPI (async), SQLAlchemy 2.0 ORM, Alembic migrations, PostgreSQL 16
- **Frontend**: React 18 + TypeScript + Vite + Tailwind CSS + TanStack Query v5
- **Container runtime**: Podman + podman-compose (Docker replacement)
- **3-service compose**: `db` (postgres:16-alpine), `backend` (port 8000), `frontend` (port 5173)

### 2. Database Schema (13 tables via `migrations/versions/0001_initial.py`)
| Table | Purpose |
|---|---|
| `companies` | Multi-tenant root |
| `shops` | 1–N shops per company |
| `employees` | All employee types |
| `employee_shop_history` | Shop assignment history |
| `minimum_wage_rates` | Dated UK min-wage rows |
| `revenue_bonus_thresholds` | Per-shop manager bonus tiers |
| `standard_hours_config` | Configurable standard hours / leave days |
| `payroll_periods` | One row per company per month |
| `payroll_records` | One row per employee per period |
| `annual_leave_balances` | Per-employee per-year balance |
| `annual_leave_transactions` | Leave taken / settled / manual |
| `pay_advances` | Upfront pay advances |
| `advance_repayments` | Repayment tracking |

### 3. Payroll Engine (`backend/app/services/payroll_engine.py`)

#### Full-time / Manager — **day-level** calculation
```
standard_days  = Mon–Fri weekdays in that calendar month (varies by month)
daily_rate     = monthly_salary / standard_days
days == std    → full salary
days  > std    → full salary + (extra_days × 8h × min_wage)  [overtime]
days  < std    → salary × (days / standard_days)             [prorated]
               → deduction = salary − base_pay
```

#### Manager bonus
- Tiered thresholds stored in DB (per-shop or company-wide)
- Bonus paid at the **highest tier** where `shop_revenue > threshold` (strictly greater)
- Zero bonus if revenue equals the threshold exactly

#### Part-time — **hour-level** (unchanged)
```
pay = hours_worked × (custom_hourly_rate OR uk_min_wage)
```

#### Final month (leaving employee)
- Salary prorated by calendar days (`leave_date.day / days_in_month`)
- Standard days prorated by actual weekdays from 1st to leave date
- Full annual leave settlement applied in the same payslip

#### Leave settlement
```
daily_rate = monthly_salary / standard_working_days_in_month
settlement = days_remaining × daily_rate   (positive = payout, negative = deduction)
```

### 4. Period Status Machine
```
DRAFT ──► SUBMITTED ──► APPROVED ──► LOCKED
           ◄──────         ◄──────
        Revert to Draft   Unapprove
```
| Status | Meaning |
|---|---|
| **DRAFT** | Being prepared — hours editable, calculations run freely |
| **SUBMITTED** | Sent for review — data frozen pending approval |
| **APPROVED** | Signed off — ready to lock and pay out |
| **LOCKED** | Finalised and paid — permanently closed, no changes |

### 5. Payroll Table — grouped by shop
- Records grouped into collapsible shop cards
- Each card shows: shop name, employee count, total hours, total gross
- Per-shop subtotals footer (base pay, overtime, deductions, bonus, advance, gross)
- Inline editing: pencil → edit → ✓ confirm or ✗ cancel
- Full-time / Manager input = **days** (step 0.5), Part-time = **hours** (step 0.25)
- Yellow badge = manually edited row; Red badge = final month row
- Manager rows with missing `shop_revenue` show an amber "missing" warning

### 6. Inline Edit Bug Fix
**Problem**: editing hours/revenue via the pencil icon saved the new values but left all calculated fields (`base_pay`, `gross_pay`, `underhours_deduction`) from a previous run untouched. Calculate All then skipped the record because it was flagged as manually edited.

**Fix**: `override_record` endpoint now runs the full payroll engine immediately after saving, so pay is always recalculated on every save. Calculate All also recalculates manually-edited records (using their saved values as inputs), rather than skipping them.

### 7. Spreadsheet Upload & Template Download
- **Upload**: drag-and-drop Excel/CSV → preview table with per-row errors/warnings → Confirm & Save
- **Template download**: pre-filled `.xlsx` per period with colour-coded cells:
  - 🟡 Yellow = required input
  - 🟢 Green = required for managers (shop revenue)
  - ⬜ Grey = read-only / N/A for that employee type
- Template now has **separate columns**: `DAYS WORKED` (FT/Manager) and `HOURS WORKED` (Part-time)
- Upload parser reads the correct column based on employee type; falls back to `hours_worked` for plain CSV backwards compatibility

### 8. Settings Page — Manager Bonus Thresholds
- Shop dropdown (names, not raw IDs) to assign thresholds per shop or company-wide
- Thresholds grouped by shop in the table
- Reminder that bonus triggers on revenue **strictly greater than** the threshold

### 9. Export
- `GET /payroll-periods/{id}/export` → formatted `.xlsx` download
- Fixed: export and template download links were using relative URLs that routed through the Vite proxy (which failed inside the container). Fixed to use the absolute `VITE_API_BASE_URL` (`http://localhost:8000`) directly from the browser.

---

## Known Issues / To Do Tomorrow

### Reload workaround
uvicorn `--reload` does not reliably detect file changes through Podman volume mounts on macOS. After every backend code change, manually restart:
```bash
PATH=/opt/homebrew/bin:$PATH podman restart payrollcalc_backend_1
```

### Not yet built
- [ ] Annual leave UI (transactions, settlement, balance display)
- [ ] Pay advances UI (record, track, auto-deduct from payslip)
- [ ] Employee detail page (leave tab + advances tab)
- [ ] Multi-company support (currently hardcoded `COMPANY_ID = 1`)
- [ ] Authentication / user roles (preparer vs approver)
- [ ] Payroll list page filters (by year, status)
- [ ] Unit tests for new day-level engine functions
- [ ] Fix `working_days_in_month` to account for UK public holidays (currently counts all Mon–Fri)
- [ ] Leave accrual automation (currently manual transactions only)

---

## How to Resume

```bash
cd ~/claude/payrollcalc

# Start everything
PATH=/opt/homebrew/bin:$PATH podman-compose up -d

# If starting fresh (new machine or wiped volume)
PATH=/opt/homebrew/bin:$PATH podman-compose up --build -d
PATH=/opt/homebrew/bin:$PATH podman-compose exec backend alembic upgrade head
PATH=/opt/homebrew/bin:$PATH podman-compose exec backend python seed.py
```

- Frontend: http://localhost:5173
- API docs: http://localhost:8000/docs

See `DEVELOPMENT.md` for the full developer guide.
