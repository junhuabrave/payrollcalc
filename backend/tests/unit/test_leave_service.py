"""Unit tests for leave_service.py helper functions (no DB required)."""
from datetime import date

import pytest

from app.services.leave_service import get_leave_year_start
from app.services.payroll_engine import calc_leave_settlement, STANDARD_HOURS
from decimal import Decimal


class TestGetLeaveYearStart:
    def test_before_anniversary(self):
        start_date = date(2023, 6, 15)
        reference = date(2024, 6, 14)
        result = get_leave_year_start(start_date, reference)
        assert result == date(2023, 6, 15)

    def test_on_anniversary(self):
        start_date = date(2023, 6, 15)
        reference = date(2024, 6, 15)
        result = get_leave_year_start(start_date, reference)
        assert result == date(2024, 6, 15)

    def test_after_anniversary(self):
        start_date = date(2023, 6, 15)
        reference = date(2024, 8, 1)
        result = get_leave_year_start(start_date, reference)
        assert result == date(2024, 6, 15)

    def test_same_year_before_anniversary(self):
        start_date = date(2024, 9, 1)
        reference = date(2024, 8, 1)
        result = get_leave_year_start(start_date, reference)
        assert result == date(2023, 9, 1)

    def test_feb_29_start_non_leap_year(self):
        # Employee started on Feb 29 in a leap year
        start_date = date(2024, 2, 29)
        reference = date(2025, 3, 1)
        # Should not raise, falls back to Feb 28
        result = get_leave_year_start(start_date, reference)
        assert result.month == 2


class TestLeaveSettlementCalculation:
    def test_partial_year_entitlement(self):
        """Employee who worked 6 months has ~14 days entitlement."""
        # 28 days / 12 months * 6 months ≈ 14 days
        # This is enforced at the service level when creating balances
        # Here we verify the settlement amount calculation
        result = calc_leave_settlement(Decimal("14"), Decimal("3000"))
        hourly = Decimal("3000") / STANDARD_HOURS
        daily = hourly * Decimal("8")
        expected = (Decimal("14") * daily).quantize(Decimal("0.01"))
        assert result == expected

    def test_settlement_with_surplus(self):
        """3 unused days → positive payout."""
        result = calc_leave_settlement(Decimal("3"), Decimal("2500"))
        assert result > Decimal("0")

    def test_settlement_with_deficit(self):
        """1 over-taken day → negative (deduction)."""
        result = calc_leave_settlement(Decimal("-1"), Decimal("2500"))
        assert result < Decimal("0")

    def test_zero_remaining(self):
        assert calc_leave_settlement(Decimal("0"), Decimal("3000")) == Decimal("0")
