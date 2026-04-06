from datetime import datetime

from pydantic import BaseModel


class CompanyCreate(BaseModel):
    name: str
    country: str = "UK"


class CompanyUpdate(BaseModel):
    name: str | None = None
    country: str | None = None


class CompanyOut(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    name: str
    country: str
    created_at: datetime


class ShopCreate(BaseModel):
    name: str
    location: str | None = None


class ShopUpdate(BaseModel):
    name: str | None = None
    location: str | None = None
    is_active: bool | None = None


class ShopOut(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    company_id: int
    name: str
    location: str | None
    is_active: bool
