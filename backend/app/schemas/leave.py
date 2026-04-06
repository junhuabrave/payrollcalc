from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel


class LeaveTransactionCreate(BaseModel):
    transaction_date: date
    days_delta: Decimal
    transaction_type: str = "MANUAL"
    notes: str | None = None


class LeaveBalanceOut(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    employee_id: int
    leave_year_start: date
    total_days: int
    days_taken: Decimal
    days_settled: Decimal
    days_remaining: Decimal | None = None

    @classmethod
    def from_orm_with_remaining(cls, obj):
        data = cls.model_validate(obj)
        data.days_remaining = Decimal(str(obj.total_days)) - obj.days_taken - obj.days_settled
        return data


class LeaveTransactionOut(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    employee_id: int
    balance_id: int | None
    payroll_record_id: int | None
    transaction_date: date
    days_delta: Decimal
    transaction_type: str
    notes: str | None
    created_at: datetime
