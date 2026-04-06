"""
Unit tests for payroll_engine.py pure functions.
No database required — all inputs are plain Python values.
"""
from datetime import date
from decimal import Decimal

import pytest

from app.services.payroll_engine import (
    STANDARD_HOURS,
    calc_fulltime_pay,
    calc_leave_settlement,
    calc_parttime_pay,
    calc_revenue_bonus,
    calc_final_month,
    calculate_record,
)

MIN_WAGE = Decimal("12.21")


class TestCalcFulltimePay:
    def test_exact_standard_hours(self):
        r = calc_fulltime_pay(STANDARD_HOURS, Decimal("3000"), MIN_WAGE)
        assert r.base_pay == Decimal("3000")
        assert r.overtime_hours == Decimal("0")
        assert r.overtime_pay == Decimal("0")
        assert r.underhours_deduction == Decimal("0")

    def test_under_hours_proportional(self):
        r = calc_fulltime_pay(Decimal("100"), Decimal("3000"), MIN_WAGE)
        expected_base = (Decimal("3000") * Decimal("100") / STANDARD_HOURS).quantize(Decimal("0.01"))
        assert r.base_pay == expected_base
        assert r.underhours_deduction == (Decimal("3000") - expected_base).quantize(Decimal("0.01"))
        assert r.overtime_hours == Decimal("0")
        assert r.overtime_pay == Decimal("0")

    def test_overtime(self):
        r = calc_fulltime_pay(Decimal("180"), Decimal("3000"), MIN_WAGE)
        assert r.base_pay == Decimal("3000")
        expected_ot_hours = Decimal("180") - STANDARD_HOURS
        expected_ot_pay = (expected_ot_hours * MIN_WAGE).quantize(Decimal("0.01"))
        assert r.overtime_hours == expected_ot_hours.quantize(Decimal("0.01"))
        assert r.overtime_pay == expected_ot_pay
        assert r.underhours_deduction == Decimal("0")

    def test_zero_hours(self):
        r = calc_fulltime_pay(Decimal("0"), Decimal("3000"), MIN_WAGE)
        assert r.base_pay == Decimal("0")
        assert r.underhours_deduction == Decimal("3000")

    def test_one_hour_under(self):
        hours = STANDARD_HOURS - Decimal("1")
        r = calc_fulltime_pay(hours, Decimal("3000"), MIN_WAGE)
        assert r.base_pay < Decimal("3000")
        assert r.underhours_deduction > Decimal("0")
        assert r.base_pay + r.underhours_deduction == Decimal("3000")

    def test_one_hour_over(self):
        hours = STANDARD_HOURS + Decimal("1")
        r = calc_fulltime_pay(hours, Decimal("3000"), MIN_WAGE)
        assert r.base_pay == Decimal("3000")
        assert r.overtime_hours == Decimal("1")
        assert r.overtime_pay == MIN_WAGE.quantize(Decimal("0.01"))


class TestCalcRevenueBonus:
    TIERS = [
        (Decimal("50000"), Decimal("500")),
        (Decimal("100000"), Decimal("1000")),
    ]

    def test_below_all_thresholds(self):
        assert calc_revenue_bonus(Decimal("20000"), self.TIERS) == Decimal("0")

    def test_hits_lower_tier(self):
        assert calc_revenue_bonus(Decimal("60000"), self.TIERS) == Decimal("500")

    def test_hits_upper_tier(self):
        assert calc_revenue_bonus(Decimal("110000"), self.TIERS) == Decimal("1000")

    def test_exactly_at_threshold_no_bonus(self):
        # strictly greater — at exactly 50000 should return 0
        assert calc_revenue_bonus(Decimal("50000"), self.TIERS) == Decimal("0")

    def test_one_above_threshold(self):
        assert calc_revenue_bonus(Decimal("50000.01"), self.TIERS) == Decimal("500")

    def test_none_revenue_returns_zero(self):
        assert calc_revenue_bonus(None, self.TIERS) == Decimal("0")

    def test_empty_thresholds(self):
        assert calc_revenue_bonus(Decimal("999999"), []) == Decimal("0")


class TestCalcParttimePay:
    def test_custom_rate(self):
        result = calc_parttime_pay(Decimal("40"), Decimal("15.00"), MIN_WAGE)
        assert result == Decimal("600.00")

    def test_uses_min_wage_when_rate_none(self):
        result = calc_parttime_pay(Decimal("40"), None, MIN_WAGE)
        assert result == (Decimal("40") * MIN_WAGE).quantize(Decimal("0.01"))

    def test_zero_hours(self):
        assert calc_parttime_pay(Decimal("0"), Decimal("15"), MIN_WAGE) == Decimal("0")

    def test_fractional_hours(self):
        result = calc_parttime_pay(Decimal("37.5"), Decimal("14.00"), MIN_WAGE)
        assert result == Decimal("525.00")


class TestCalcLeaveSettlement:
    def test_surplus_days_payout(self):
        # 5 unused days, salary=3000
        # hourly = 3000 / 162.85; daily = hourly * 8
        result = calc_leave_settlement(Decimal("5"), Decimal("3000"))
        hourly = Decimal("3000") / STANDARD_HOURS
        daily = hourly * Decimal("8")
        expected = (Decimal("5") * daily).quantize(Decimal("0.01"))
        assert result == expected
        assert result > Decimal("0")

    def test_deficit_days_deduction(self):
        result = calc_leave_settlement(Decimal("-2"), Decimal("3000"))
        assert result < Decimal("0")

    def test_zero_days(self):
        assert calc_leave_settlement(Decimal("0"), Decimal("3000")) == Decimal("0")

    def test_one_day(self):
        result = calc_leave_settlement(Decimal("1"), Decimal("3000"))
        hourly = Decimal("3000") / STANDARD_HOURS
        expected = (hourly * Decimal("8")).quantize(Decimal("0.01"))
        assert result == expected


class TestCalcFinalMonth:
    def test_leaves_on_15th_of_30_day_month(self):
        # June has 30 days; leaving on June 15
        result = calc_final_month(
            leave_date=date(2025, 6, 15),
            monthly_salary=Decimal("3000"),
            hours_worked=Decimal("80"),
            leave_days_remaining=Decimal("5"),
            min_wage=MIN_WAGE,
            is_manager=False,
            shop_revenue=None,
            bonus_thresholds=[],
            advance_deduction=Decimal("0"),
        )
        assert result.is_final_month is True
        # prorated salary = 3000 * 15/30 = 1500
        assert result.base_pay + result.underhours_deduction == Decimal("1500")

    def test_manager_gets_bonus_in_final_month(self):
        tiers = [(Decimal("50000"), Decimal("500"))]
        result = calc_final_month(
            leave_date=date(2025, 6, 30),
            monthly_salary=Decimal("3000"),
            hours_worked=Decimal("162.85"),
            leave_days_remaining=Decimal("0"),
            min_wage=MIN_WAGE,
            is_manager=True,
            shop_revenue=Decimal("60000"),
            bonus_thresholds=tiers,
            advance_deduction=Decimal("0"),
        )
        assert result.revenue_bonus == Decimal("500")

    def test_advance_deducted(self):
        result = calc_final_month(
            leave_date=date(2025, 6, 30),
            monthly_salary=Decimal("3000"),
            hours_worked=Decimal("162.85"),
            leave_days_remaining=Decimal("0"),
            min_wage=MIN_WAGE,
            is_manager=False,
            shop_revenue=None,
            bonus_thresholds=[],
            advance_deduction=Decimal("200"),
        )
        assert result.advance_deduction == Decimal("200")
        assert result.gross_pay == result.base_pay + result.leave_settlement - Decimal("200")

    def test_leave_settlement_included(self):
        result = calc_final_month(
            leave_date=date(2025, 6, 30),
            monthly_salary=Decimal("3000"),
            hours_worked=Decimal("162.85"),
            leave_days_remaining=Decimal("3"),
            min_wage=MIN_WAGE,
            is_manager=False,
            shop_revenue=None,
            bonus_thresholds=[],
            advance_deduction=Decimal("0"),
        )
        assert result.leave_settlement > Decimal("0")


class TestCalculateRecord:
    def test_fulltime_normal_month(self):
        result = calculate_record(
            employee_type="FULL_TIME",
            monthly_salary=Decimal("3000"),
            hourly_rate=None,
            hours_worked=STANDARD_HOURS,
            shop_revenue=None,
            bonus_thresholds=[],
            advance_deduction=Decimal("0"),
            leave_days_remaining=Decimal("0"),
            min_wage=MIN_WAGE,
            is_final_month=False,
            leave_date=None,
        )
        assert result.gross_pay == Decimal("3000")
        assert result.overtime_pay == Decimal("0")

    def test_parttime_uses_min_wage(self):
        result = calculate_record(
            employee_type="PART_TIME",
            monthly_salary=None,
            hourly_rate=None,
            hours_worked=Decimal("40"),
            shop_revenue=None,
            bonus_thresholds=[],
            advance_deduction=Decimal("0"),
            leave_days_remaining=Decimal("0"),
            min_wage=MIN_WAGE,
            is_final_month=False,
            leave_date=None,
        )
        assert result.gross_pay == (Decimal("40") * MIN_WAGE).quantize(Decimal("0.01"))

    def test_advance_reduces_gross(self):
        result = calculate_record(
            employee_type="FULL_TIME",
            monthly_salary=Decimal("3000"),
            hourly_rate=None,
            hours_worked=STANDARD_HOURS,
            shop_revenue=None,
            bonus_thresholds=[],
            advance_deduction=Decimal("200"),
            leave_days_remaining=Decimal("0"),
            min_wage=MIN_WAGE,
            is_final_month=False,
            leave_date=None,
        )
        assert result.gross_pay == Decimal("2800")

    def test_manager_bonus_added(self):
        tiers = [(Decimal("50000"), Decimal("500"))]
        result = calculate_record(
            employee_type="MANAGER",
            monthly_salary=Decimal("4000"),
            hourly_rate=None,
            hours_worked=STANDARD_HOURS,
            shop_revenue=Decimal("60000"),
            bonus_thresholds=tiers,
            advance_deduction=Decimal("0"),
            leave_days_remaining=Decimal("0"),
            min_wage=MIN_WAGE,
            is_final_month=False,
            leave_date=None,
        )
        assert result.revenue_bonus == Decimal("500")
        assert result.gross_pay == Decimal("4500")

    def test_final_month_delegates_to_final_calc(self):
        result = calculate_record(
            employee_type="FULL_TIME",
            monthly_salary=Decimal("3000"),
            hourly_rate=None,
            hours_worked=Decimal("80"),
            shop_revenue=None,
            bonus_thresholds=[],
            advance_deduction=Decimal("0"),
            leave_days_remaining=Decimal("2"),
            min_wage=MIN_WAGE,
            is_final_month=True,
            leave_date=date(2025, 6, 15),
        )
        assert result.is_final_month is True
        assert result.leave_settlement != Decimal("0")

    def test_min_wage_lookup_exact_date(self):
        """Engine should use rate passed in — rate selection is tested at service level."""
        result = calculate_record(
            employee_type="PART_TIME",
            monthly_salary=None,
            hourly_rate=None,
            hours_worked=Decimal("10"),
            shop_revenue=None,
            bonus_thresholds=[],
            advance_deduction=Decimal("0"),
            leave_days_remaining=Decimal("0"),
            min_wage=Decimal("12.00"),
            is_final_month=False,
            leave_date=None,
        )
        assert result.gross_pay == Decimal("120.00")
