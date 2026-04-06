from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, Numeric, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class MinimumWageRate(Base):
    __tablename__ = "minimum_wage_rates"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    company_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("companies.id"))
    rate: Mapped[float] = mapped_column(Numeric(8, 2), nullable=False)
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    effective_to: Mapped[date | None] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class RevenueBonusThreshold(Base):
    __tablename__ = "revenue_bonus_thresholds"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    company_id: Mapped[int] = mapped_column(Integer, ForeignKey("companies.id"), nullable=False)
    shop_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("shops.id"))
    revenue_threshold: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    bonus_amount: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class StandardHoursConfig(Base):
    __tablename__ = "standard_hours_config"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    company_id: Mapped[int] = mapped_column(Integer, ForeignKey("companies.id"), nullable=False)
    standard_monthly_hours: Mapped[float] = mapped_column(Numeric(6, 2), default=162.85, server_default="162.85")
    annual_leave_days: Mapped[int] = mapped_column(Integer, default=28, server_default="28")
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
