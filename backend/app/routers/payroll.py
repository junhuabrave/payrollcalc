from datetime import date, datetime
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import get_db
from app.models.company import Company
from app.models.config import MinimumWageRate, RevenueBonusThreshold
from app.models.employee import Employee
from app.models.payroll import PayrollPeriod, PayrollRecord
from app.schemas.payroll import (
    PayrollPeriodCreate,
    PayrollPeriodOut,
    PayrollPeriodUpdate,
    PayrollRecordOut,
    PayrollRecordOverride,
)
from app.services.export_service import export_payroll_period
from app.services.leave_service import get_current_leave_balance
from app.services.payroll_engine import calculate_record

router = APIRouter(tags=["payroll"])

VALID_STATUS_TRANSITIONS = {
    "DRAFT": ["SUBMITTED"],
    "SUBMITTED": ["APPROVED", "DRAFT"],
    "APPROVED": ["LOCKED", "SUBMITTED"],
    "LOCKED": [],
}


# ── Internal helpers ─────────────────────────────────────────────────────────

async def _get_min_wage(db: AsyncSession, company_id: int, pay_date: date) -> Decimal:
    result = await db.execute(
        select(MinimumWageRate)
        .where(
            MinimumWageRate.effective_from <= pay_date,
            MinimumWageRate.company_id.in_([company_id, None]),
        )
        .order_by(MinimumWageRate.company_id.nullslast(), MinimumWageRate.effective_from.desc())
    )
    rate = result.scalars().first()
    if not rate:
        return Decimal("12.21")
    return Decimal(str(rate.rate))


async def _get_bonus_thresholds(
    db: AsyncSession, company_id: int, shop_id: int | None
) -> list[tuple[Decimal, Decimal]]:
    q = select(RevenueBonusThreshold).where(
        RevenueBonusThreshold.company_id == company_id,
        RevenueBonusThreshold.is_active == True,  # noqa: E712
    )
    if shop_id:
        q = q.where(
            (RevenueBonusThreshold.shop_id == shop_id) | (RevenueBonusThreshold.shop_id.is_(None))
        )
    result = await db.execute(q)
    return [(Decimal(str(t.revenue_threshold)), Decimal(str(t.bonus_amount))) for t in result.scalars().all()]


async def _apply_engine_to_record(
    db: AsyncSession,
    record: PayrollRecord,
    emp: Employee,
    period: PayrollPeriod,
    min_wage: Decimal,
) -> None:
    """Run the payroll engine for one employee and write results onto the record in place.

    Uses whatever hours_worked / shop_revenue are already stored on the record as inputs,
    so this works correctly for both fresh records and manually-edited ones.
    """
    pay_date = date(period.year, period.month, 1)

    is_final = bool(
        emp.end_date
        and emp.end_date.year == period.year
        and emp.end_date.month == period.month
    )

    thresholds = await _get_bonus_thresholds(db, period.company_id, emp.shop_id)

    leave_days_remaining = Decimal("0")
    if is_final and emp.employee_type in ("FULL_TIME", "MANAGER"):
        balance = await get_current_leave_balance(db, emp, pay_date)
        leave_days_remaining = (
            Decimal(str(balance.total_days))
            - Decimal(str(balance.days_taken))
            - Decimal(str(balance.days_settled))
        )

    quantity_worked = Decimal(str(record.hours_worked or 0))
    shop_revenue = Decimal(str(record.shop_revenue)) if record.shop_revenue else None

    result = calculate_record(
        employee_type=emp.employee_type,
        monthly_salary=Decimal(str(emp.monthly_salary)) if emp.monthly_salary else None,
        hourly_rate=Decimal(str(emp.hourly_rate)) if emp.hourly_rate else None,
        quantity_worked=quantity_worked,
        shop_revenue=shop_revenue,
        bonus_thresholds=thresholds,
        advance_deduction=Decimal("0"),
        leave_days_remaining=leave_days_remaining,
        min_wage=min_wage,
        is_final_month=is_final,
        leave_date=emp.end_date if is_final else None,
        year=period.year,
        month=period.month,
    )

    record.employee_type_snapshot = emp.employee_type
    record.shop_id = emp.shop_id
    record.base_pay = result.base_pay
    record.overtime_hours = result.overtime_hours
    record.overtime_pay = result.overtime_pay
    record.underhours_deduction = result.underhours_deduction
    record.revenue_bonus = result.revenue_bonus
    record.advance_deduction = result.advance_deduction
    record.leave_settlement = result.leave_settlement
    record.is_final_month = is_final
    record.gross_pay = result.gross_pay
    record.calculated_at = datetime.utcnow()


# ── Routes ───────────────────────────────────────────────────────────────────

@router.get("/companies/{company_id}/payroll-periods", response_model=list[PayrollPeriodOut])
async def list_periods(company_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(PayrollPeriod)
        .where(PayrollPeriod.company_id == company_id)
        .order_by(PayrollPeriod.year.desc(), PayrollPeriod.month.desc())
    )
    return result.scalars().all()


@router.post("/companies/{company_id}/payroll-periods", response_model=PayrollPeriodOut, status_code=201)
async def create_period(
    company_id: int,
    body: PayrollPeriodCreate,
    db: AsyncSession = Depends(get_db),
):
    company = await db.get(Company, company_id)
    if not company:
        raise HTTPException(404, "Company not found")
    if not (1 <= body.month <= 12):
        raise HTTPException(400, "month must be 1–12")
    period = PayrollPeriod(company_id=company_id, year=body.year, month=body.month, status="DRAFT")
    db.add(period)
    try:
        await db.commit()
    except Exception:
        await db.rollback()
        raise HTTPException(409, "Payroll period already exists for this month")
    await db.refresh(period)
    return period


@router.get("/payroll-periods/{period_id}", response_model=PayrollPeriodOut)
async def get_period(period_id: int, db: AsyncSession = Depends(get_db)):
    period = await db.get(PayrollPeriod, period_id)
    if not period:
        raise HTTPException(404, "Period not found")
    return period


@router.patch("/payroll-periods/{period_id}", response_model=PayrollPeriodOut)
async def update_period_status(
    period_id: int,
    body: PayrollPeriodUpdate,
    db: AsyncSession = Depends(get_db),
):
    period = await db.get(PayrollPeriod, period_id)
    if not period:
        raise HTTPException(404, "Period not found")
    allowed = VALID_STATUS_TRANSITIONS.get(period.status, [])
    if body.status not in allowed:
        raise HTTPException(400, f"Cannot transition from {period.status} to {body.status}")
    period.status = body.status
    await db.commit()
    await db.refresh(period)
    return period


@router.get("/payroll-periods/{period_id}/records", response_model=list[PayrollRecordOut])
async def list_records(period_id: int, db: AsyncSession = Depends(get_db)):
    period = await db.get(PayrollPeriod, period_id)
    if not period:
        raise HTTPException(404, "Period not found")
    result = await db.execute(
        select(PayrollRecord)
        .where(PayrollRecord.payroll_period_id == period_id)
        .order_by(PayrollRecord.employee_id)
    )
    return result.scalars().all()


@router.post("/payroll-periods/{period_id}/calculate", response_model=list[PayrollRecordOut])
async def calculate_period(period_id: int, db: AsyncSession = Depends(get_db)):
    """Run the payroll engine for every employee in the period.

    Manually-edited records are recalculated using their saved hours_worked/shop_revenue
    as inputs — the user's entries are preserved, but pay is always freshly computed.
    """
    period = await db.get(PayrollPeriod, period_id)
    if not period:
        raise HTTPException(404, "Period not found")
    if period.status == "LOCKED":
        raise HTTPException(409, "Cannot recalculate a LOCKED period")

    pay_date = date(period.year, period.month, 1)
    min_wage = await _get_min_wage(db, period.company_id, pay_date)

    emp_result = await db.execute(
        select(Employee).where(
            Employee.company_id == period.company_id,
            Employee.is_active == True,  # noqa: E712
        )
    )
    employees = emp_result.scalars().all()

    records = []
    for emp in employees:
        existing_result = await db.execute(
            select(PayrollRecord).where(
                PayrollRecord.payroll_period_id == period_id,
                PayrollRecord.employee_id == emp.id,
            )
        )
        existing = existing_result.scalar_one_or_none()

        if existing:
            # Recalculate using whatever hours/revenue are on the record
            # (preserves manually-entered values as inputs)
            await _apply_engine_to_record(db, existing, emp, period, min_wage)
            records.append(existing)
        else:
            record = PayrollRecord(
                payroll_period_id=period_id,
                employee_id=emp.id,
                hours_worked=Decimal("0"),
                shop_revenue=None,
            )
            db.add(record)
            await db.flush()  # get record.id before engine runs
            await _apply_engine_to_record(db, record, emp, period, min_wage)
            records.append(record)

    await db.commit()
    for r in records:
        await db.refresh(r)
    return records


@router.put("/payroll-periods/{period_id}/records/{employee_id}", response_model=PayrollRecordOut)
async def override_record(
    period_id: int,
    employee_id: int,
    body: PayrollRecordOverride,
    db: AsyncSession = Depends(get_db),
):
    """Save manually-entered hours/revenue for one employee and immediately recalculate pay."""
    period = await db.get(PayrollPeriod, period_id)
    if not period:
        raise HTTPException(404, "Period not found")
    if period.status == "LOCKED":
        raise HTTPException(409, "Cannot edit a LOCKED period")

    result = await db.execute(
        select(PayrollRecord).where(
            PayrollRecord.payroll_period_id == period_id,
            PayrollRecord.employee_id == employee_id,
        )
    )
    record = result.scalar_one_or_none()
    if not record:
        raise HTTPException(404, "Record not found")

    emp = await db.get(Employee, employee_id)
    if not emp:
        raise HTTPException(404, "Employee not found")

    # Save the user's input fields onto the record
    input_fields = {"hours_worked", "shop_revenue", "notes"}
    for field, value in body.model_dump(exclude_none=True).items():
        if field in input_fields:
            setattr(record, field, value)
    record.is_manually_edited = True

    # Re-run the engine with the new inputs so pay is always up to date
    pay_date = date(period.year, period.month, 1)
    min_wage = await _get_min_wage(db, period.company_id, pay_date)
    await _apply_engine_to_record(db, record, emp, period, min_wage)

    await db.commit()
    await db.refresh(record)
    return record


@router.get("/payroll-periods/{period_id}/export")
async def export_period(period_id: int, db: AsyncSession = Depends(get_db)):
    period = await db.get(PayrollPeriod, period_id)
    if not period:
        raise HTTPException(404, "Period not found")
    xlsx_bytes = await export_payroll_period(db, period)
    filename = f"payroll_{period.year}_{period.month:02d}.xlsx"
    return Response(
        content=xlsx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
