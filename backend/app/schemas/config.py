from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel


class MinWageCreate(BaseModel):
    rate: Decimal
    effective_from: date
    effective_to: date | None = None


class MinWageOut(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    company_id: int | None
    rate: Decimal
    effective_from: date
    effective_to: date | None
    created_at: datetime


class BonusThresholdCreate(BaseModel):
    shop_id: int | None = None
    revenue_threshold: Decimal
    bonus_amount: Decimal


class BonusThresholdUpdate(BaseModel):
    shop_id: int | None = None
    revenue_threshold: Decimal | None = None
    bonus_amount: Decimal | None = None
    is_active: bool | None = None


class BonusThresholdOut(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    company_id: int
    shop_id: int | None
    revenue_threshold: Decimal
    bonus_amount: Decimal
    is_active: bool
