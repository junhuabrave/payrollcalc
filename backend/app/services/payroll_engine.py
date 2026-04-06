"""
Payroll calculation engine — pure functions only.
All monetary values use Decimal to avoid floating-point drift.

Full-time / Manager: calculated at DAY level.
  - Input quantity = days worked in the month (decimal, e.g. 20.5)
  - Standard = Mon–Fri working days in that calendar month
  - Overtime = extra days × 8h × min_wage

Part-time: calculated at HOUR level (unchanged).
"""
import calendar
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

HOURS_PER_DAY = Decimal("8")
TWO_DP = Decimal("0.01")


def _d(value) -> Decimal:
    """Convert any numeric value to Decimal safely."""
    if value is None:
        return Decimal("0")
    return Decimal(str(value))


def working_days_in_month(year: int, month: int) -> int:
    """Count Monday–Friday weekdays in the given month."""
    _, days_in_month = calendar.monthrange(year, month)
    return sum(
        1 for day in range(1, days_in_month + 1)
        if date(year, month, day).weekday() < 5
    )


def working_days_up_to(year: int, month: int, last_day: int) -> int:
    """Count Mon–Fri weekdays from the 1st up to and including last_day."""
    return sum(
        1 for day in range(1, last_day + 1)
        if date(year, month, day).weekday() < 5
    )


@dataclass
class FulltimePayResult:
    base_pay: Decimal
    overtime_hours: Decimal
    overtime_pay: Decimal
    underhours_deduction: Decimal


@dataclass
class PayrollCalculationResult:
    base_pay: Decimal
    overtime_hours: Decimal
    overtime_pay: Decimal
    underhours_deduction: Decimal
    revenue_bonus: Decimal
    advance_deduction: Decimal
    leave_settlement: Decimal
    gross_pay: Decimal
    is_final_month: bool


def calc_fulltime_pay(
    days_worked: Decimal,
    standard_days: int,
    monthly_salary: Decimal,
    min_wage: Decimal,
) -> FulltimePayResult:
    """
    Full-time / manager base pay — day-level calculation.

    - days == standard_days : full monthly salary, no overtime
    - days  > standard_days : full salary + overtime at min_wage for excess days (each day = 8h)
    - days  < standard_days : prorated salary (salary × days / standard_days),
                               deduction = salary − base_pay
    """
    std = Decimal(str(standard_days))
    salary = _d(monthly_salary)
    days = _d(days_worked)

    if days >= std:
        overtime_days = days - std
        overtime_hours = (overtime_days * HOURS_PER_DAY).quantize(TWO_DP, ROUND_HALF_UP)
        overtime_pay = (overtime_hours * _d(min_wage)).quantize(TWO_DP, ROUND_HALF_UP)
        return FulltimePayResult(
            base_pay=salary,
            overtime_hours=overtime_hours,
            overtime_pay=overtime_pay,
            underhours_deduction=Decimal("0"),
        )
    else:
        base_pay = (salary * days / std).quantize(TWO_DP, ROUND_HALF_UP)
        deduction = (salary - base_pay).quantize(TWO_DP, ROUND_HALF_UP)
        return FulltimePayResult(
            base_pay=base_pay,
            overtime_hours=Decimal("0"),
            overtime_pay=Decimal("0"),
            underhours_deduction=deduction,
        )


def calc_revenue_bonus(
    shop_revenue: Decimal | None,
    thresholds: list[tuple[Decimal, Decimal]],
) -> Decimal:
    """
    Tiered manager bonus based on shop revenue.

    thresholds: list of (revenue_threshold, bonus_amount).
    Returns the bonus for the highest tier where shop_revenue STRICTLY EXCEEDS threshold.
    Returns 0 if no tier matched or revenue is None.
    """
    if shop_revenue is None:
        return Decimal("0")
    revenue = _d(shop_revenue)
    for threshold, bonus in sorted(thresholds, key=lambda x: x[0], reverse=True):
        if revenue > _d(threshold):
            return _d(bonus)
    return Decimal("0")


def calc_parttime_pay(
    hours_worked: Decimal,
    hourly_rate: Decimal | None,
    min_wage: Decimal,
) -> Decimal:
    """Part-time pay = hours × rate. Falls back to min_wage if no custom rate."""
    rate = _d(hourly_rate) if hourly_rate is not None else _d(min_wage)
    return (_d(hours_worked) * rate).quantize(TWO_DP, ROUND_HALF_UP)


def calc_leave_settlement(
    days_remaining: Decimal,
    monthly_salary: Decimal,
    standard_days: int,
) -> Decimal:
    """
    Monetary value of remaining annual leave days.

    daily_rate  = monthly_salary / standard_working_days_in_month
    settlement  = days_remaining × daily_rate

    Positive = payout to employee (unused leave).
    Negative = deduction from employee (over-taken leave).
    """
    daily_rate = _d(monthly_salary) / Decimal(str(standard_days))
    return (_d(days_remaining) * daily_rate).quantize(TWO_DP, ROUND_HALF_UP)


def calc_final_month(
    leave_date: date,
    monthly_salary: Decimal,
    days_worked: Decimal,
    leave_days_remaining: Decimal,
    min_wage: Decimal,
    is_manager: bool,
    shop_revenue: Decimal | None,
    bonus_thresholds: list[tuple[Decimal, Decimal]],
    advance_deduction: Decimal,
) -> PayrollCalculationResult:
    """
    Final month calculation for a leaving full-time/manager employee.

    Salary is prorated by calendar days (leave_date.day / days_in_month).
    Standard working days are counted as Mon–Fri from the 1st to leave_date.
    Full annual leave settlement is applied on the remaining balance.
    """
    days_in_month = calendar.monthrange(leave_date.year, leave_date.month)[1]
    cal_proration = Decimal(str(leave_date.day)) / Decimal(str(days_in_month))

    prorated_salary = (_d(monthly_salary) * cal_proration).quantize(TWO_DP, ROUND_HALF_UP)
    prorated_std_days = working_days_up_to(leave_date.year, leave_date.month, leave_date.day)

    ft_result = calc_fulltime_pay(
        days_worked=_d(days_worked),
        standard_days=prorated_std_days,
        monthly_salary=prorated_salary,
        min_wage=_d(min_wage),
    )

    revenue_bonus = Decimal("0")
    if is_manager:
        revenue_bonus = calc_revenue_bonus(shop_revenue, bonus_thresholds)

    # Leave settlement uses the full-month standard days for daily rate consistency
    full_std_days = working_days_in_month(leave_date.year, leave_date.month)
    leave_settlement = calc_leave_settlement(
        days_remaining=_d(leave_days_remaining),
        monthly_salary=_d(monthly_salary),
        standard_days=full_std_days,
    )

    gross = (
        ft_result.base_pay
        + ft_result.overtime_pay
        + revenue_bonus
        + leave_settlement
        - _d(advance_deduction)
    ).quantize(TWO_DP, ROUND_HALF_UP)

    return PayrollCalculationResult(
        base_pay=ft_result.base_pay,
        overtime_hours=ft_result.overtime_hours,
        overtime_pay=ft_result.overtime_pay,
        underhours_deduction=ft_result.underhours_deduction,
        revenue_bonus=revenue_bonus,
        advance_deduction=_d(advance_deduction),
        leave_settlement=leave_settlement,
        gross_pay=gross,
        is_final_month=True,
    )


def calculate_record(
    employee_type: str,
    monthly_salary: Decimal | None,
    hourly_rate: Decimal | None,
    quantity_worked: Decimal,       # days for FULL_TIME/MANAGER, hours for PART_TIME
    shop_revenue: Decimal | None,
    bonus_thresholds: list[tuple[Decimal, Decimal]],
    advance_deduction: Decimal,
    leave_days_remaining: Decimal,
    min_wage: Decimal,
    is_final_month: bool,
    leave_date: date | None,
    year: int,
    month: int,
) -> PayrollCalculationResult:
    """
    Top-level orchestration.

    quantity_worked = days worked  for FULL_TIME / MANAGER
                    = hours worked for PART_TIME
    """
    if is_final_month and leave_date is not None and employee_type in ("FULL_TIME", "MANAGER"):
        return calc_final_month(
            leave_date=leave_date,
            monthly_salary=_d(monthly_salary),
            days_worked=_d(quantity_worked),
            leave_days_remaining=_d(leave_days_remaining),
            min_wage=_d(min_wage),
            is_manager=(employee_type == "MANAGER"),
            shop_revenue=shop_revenue,
            bonus_thresholds=bonus_thresholds,
            advance_deduction=_d(advance_deduction),
        )

    if employee_type == "PART_TIME":
        base_pay = calc_parttime_pay(
            hours_worked=_d(quantity_worked),
            hourly_rate=hourly_rate,
            min_wage=_d(min_wage),
        )
        gross = (base_pay - _d(advance_deduction)).quantize(TWO_DP, ROUND_HALF_UP)
        return PayrollCalculationResult(
            base_pay=base_pay,
            overtime_hours=Decimal("0"),
            overtime_pay=Decimal("0"),
            underhours_deduction=Decimal("0"),
            revenue_bonus=Decimal("0"),
            advance_deduction=_d(advance_deduction),
            leave_settlement=Decimal("0"),
            gross_pay=gross,
            is_final_month=False,
        )

    # FULL_TIME or MANAGER — day-level
    std_days = working_days_in_month(year, month)
    ft = calc_fulltime_pay(
        days_worked=_d(quantity_worked),
        standard_days=std_days,
        monthly_salary=_d(monthly_salary),
        min_wage=_d(min_wage),
    )
    revenue_bonus = Decimal("0")
    if employee_type == "MANAGER":
        revenue_bonus = calc_revenue_bonus(shop_revenue, bonus_thresholds)

    gross = (
        ft.base_pay + ft.overtime_pay + revenue_bonus - _d(advance_deduction)
    ).quantize(TWO_DP, ROUND_HALF_UP)

    return PayrollCalculationResult(
        base_pay=ft.base_pay,
        overtime_hours=ft.overtime_hours,
        overtime_pay=ft.overtime_pay,
        underhours_deduction=ft.underhours_deduction,
        revenue_bonus=revenue_bonus,
        advance_deduction=_d(advance_deduction),
        leave_settlement=Decimal("0"),
        gross_pay=gross,
        is_final_month=False,
    )
