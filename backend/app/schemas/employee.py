from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, model_validator


EmployeeType = Literal["FULL_TIME", "PART_TIME", "MANAGER"]


class EmployeeCreate(BaseModel):
    shop_id: int | None = None
    first_name: str
    last_name: str
    employee_code: str
    employee_type: EmployeeType
    monthly_salary: Decimal | None = None
    hourly_rate: Decimal | None = None
    start_date: date
    annual_leave_days: int = 28

    @model_validator(mode="after")
    def validate_rate(self):
        if self.employee_type in ("FULL_TIME", "MANAGER") and self.monthly_salary is None:
            raise ValueError("monthly_salary is required for FULL_TIME and MANAGER employees")
        if self.employee_type == "PART_TIME" and self.monthly_salary is not None:
            raise ValueError("monthly_salary must be null for PART_TIME employees")
        return self


class EmployeeUpdate(BaseModel):
    shop_id: int | None = None
    first_name: str | None = None
    last_name: str | None = None
    employee_type: EmployeeType | None = None
    monthly_salary: Decimal | None = None
    hourly_rate: Decimal | None = None
    annual_leave_days: int | None = None
    is_active: bool | None = None


class OffboardRequest(BaseModel):
    end_date: date


class EmployeeOut(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    company_id: int
    shop_id: int | None
    first_name: str
    last_name: str
    employee_code: str
    employee_type: str
    monthly_salary: Decimal | None
    hourly_rate: Decimal | None
    start_date: date
    end_date: date | None
    is_active: bool
    annual_leave_days: int
    created_at: datetime
    updated_at: datetime
