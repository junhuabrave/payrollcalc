from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel


class PayrollPeriodCreate(BaseModel):
    year: int
    month: int


class PayrollPeriodUpdate(BaseModel):
    status: str


class PayrollPeriodOut(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    company_id: int
    year: int
    month: int
    status: str
    created_at: datetime
    updated_at: datetime


class PayrollRecordInput(BaseModel):
    hours_worked: Decimal | None = None
    shop_revenue: Decimal | None = None
    notes: str | None = None


class PayrollRecordOverride(BaseModel):
    hours_worked: Decimal | None = None
    shop_revenue: Decimal | None = None
    base_pay: Decimal | None = None
    overtime_hours: Decimal | None = None
    overtime_pay: Decimal | None = None
    underhours_deduction: Decimal | None = None
    revenue_bonus: Decimal | None = None
    advance_deduction: Decimal | None = None
    leave_settlement: Decimal | None = None
    gross_pay: Decimal | None = None
    notes: str | None = None


class PayrollRecordOut(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    payroll_period_id: int
    employee_id: int
    shop_id: int | None
    employee_type_snapshot: str | None
    hours_worked: Decimal | None
    shop_revenue: Decimal | None
    base_pay: Decimal | None
    overtime_hours: Decimal
    overtime_pay: Decimal
    underhours_deduction: Decimal
    revenue_bonus: Decimal
    advance_deduction: Decimal
    leave_settlement: Decimal
    is_final_month: bool
    gross_pay: Decimal | None
    is_manually_edited: bool
    notes: str | None
    calculated_at: datetime | None
    created_at: datetime
    updated_at: datetime
