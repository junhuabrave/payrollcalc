"""Annual leave balance management and settlement logic."""
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.employee import Employee
from app.models.leave import AnnualLeaveBalance, AnnualLeaveTransaction
from app.services.payroll_engine import calc_leave_settlement

TWO_DP = Decimal("0.01")


def get_leave_year_start(start_date: date, reference_date: date) -> date:
    """Return the start of the 12-month leave year that contains reference_date."""
    year = reference_date.year
    # anniversary month/day
    anniversary_month = start_date.month
    anniversary_day = start_date.day
    try:
        anniversary_this_year = date(year, anniversary_month, anniversary_day)
    except ValueError:
        # e.g. Feb 29 in a non-leap year
        anniversary_this_year = date(year, anniversary_month, 28)

    if reference_date >= anniversary_this_year:
        return anniversary_this_year
    else:
        try:
            return date(year - 1, anniversary_month, anniversary_day)
        except ValueError:
            return date(year - 1, anniversary_month, 28)


async def get_or_create_leave_balance(
    db: AsyncSession,
    employee: Employee,
    leave_year_start: date,
) -> AnnualLeaveBalance:
    result = await db.execute(
        select(AnnualLeaveBalance).where(
            AnnualLeaveBalance.employee_id == employee.id,
            AnnualLeaveBalance.leave_year_start == leave_year_start,
        )
    )
    balance = result.scalar_one_or_none()
    if balance is None:
        balance = AnnualLeaveBalance(
            employee_id=employee.id,
            leave_year_start=leave_year_start,
            total_days=employee.annual_leave_days,
            days_taken=Decimal("0"),
            days_settled=Decimal("0"),
        )
        db.add(balance)
        await db.flush()
    return balance


async def get_current_leave_balance(
    db: AsyncSession,
    employee: Employee,
    reference_date: date,
) -> AnnualLeaveBalance:
    leave_year_start = get_leave_year_start(employee.start_date, reference_date)
    return await get_or_create_leave_balance(db, employee, leave_year_start)


async def record_leave_taken(
    db: AsyncSession,
    employee: Employee,
    days: Decimal,
    transaction_date: date,
    notes: str | None = None,
    payroll_record_id: int | None = None,
) -> AnnualLeaveTransaction:
    balance = await get_current_leave_balance(db, employee, transaction_date)
    balance.days_taken = (Decimal(str(balance.days_taken)) + days).quantize(TWO_DP, ROUND_HALF_UP)
    tx = AnnualLeaveTransaction(
        employee_id=employee.id,
        balance_id=balance.id,
        payroll_record_id=payroll_record_id,
        transaction_date=transaction_date,
        days_delta=-abs(days),
        transaction_type="TAKEN",
        notes=notes,
    )
    db.add(tx)
    await db.flush()
    return tx


async def settle_annual_leave(
    db: AsyncSession,
    employee: Employee,
    settlement_date: date,
    payroll_record_id: int | None = None,
) -> tuple[Decimal, AnnualLeaveTransaction]:
    """
    Settle the current leave year balance.
    Returns (settlement_amount_gbp, transaction).
    Positive = payout, Negative = deduction.
    """
    balance = await get_current_leave_balance(db, employee, settlement_date)
    days_taken = Decimal(str(balance.days_taken))
    days_settled = Decimal(str(balance.days_settled))
    total = Decimal(str(balance.total_days))
    days_remaining = total - days_taken - days_settled

    if employee.monthly_salary is None:
        raise ValueError("Cannot settle leave for PART_TIME employee without monthly_salary")

    settlement_amount = calc_leave_settlement(
        days_remaining=days_remaining,
        monthly_salary=Decimal(str(employee.monthly_salary)),
    )

    tx_type = "SETTLEMENT_PAYOUT" if days_remaining >= 0 else "SETTLEMENT_DEDUCTION"
    tx = AnnualLeaveTransaction(
        employee_id=employee.id,
        balance_id=balance.id,
        payroll_record_id=payroll_record_id,
        transaction_date=settlement_date,
        days_delta=days_remaining,
        transaction_type=tx_type,
        notes=f"Annual leave settlement: {days_remaining} days",
    )
    db.add(tx)

    balance.days_settled = (days_settled + days_remaining).quantize(TWO_DP, ROUND_HALF_UP)
    await db.flush()
    return settlement_amount, tx
