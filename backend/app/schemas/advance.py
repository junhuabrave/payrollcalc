from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel


class AdvanceCreate(BaseModel):
    advance_date: date
    amount: Decimal
    notes: str | None = None


class AdvanceUpdate(BaseModel):
    amount_repaid: Decimal | None = None
    is_fully_repaid: bool | None = None
    notes: str | None = None


class AdvanceOut(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    employee_id: int
    advance_date: date
    amount: Decimal
    amount_repaid: Decimal
    is_fully_repaid: bool
    notes: str | None
    created_at: datetime
