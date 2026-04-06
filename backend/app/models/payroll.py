from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, Numeric, SmallInteger, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class PayrollPeriod(Base):
    __tablename__ = "payroll_periods"
    __table_args__ = (UniqueConstraint("company_id", "year", "month", name="uq_payroll_period"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    company_id: Mapped[int] = mapped_column(Integer, ForeignKey("companies.id"), nullable=False)
    year: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    month: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    # DRAFT, SUBMITTED, APPROVED, LOCKED
    status: Mapped[str] = mapped_column(String(20), default="DRAFT", server_default="DRAFT")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    records: Mapped[list["PayrollRecord"]] = relationship("PayrollRecord", back_populates="period")


class PayrollRecord(Base):
    __tablename__ = "payroll_records"
    __table_args__ = (UniqueConstraint("payroll_period_id", "employee_id", name="uq_payroll_record"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    payroll_period_id: Mapped[int] = mapped_column(Integer, ForeignKey("payroll_periods.id"), nullable=False)
    employee_id: Mapped[int] = mapped_column(Integer, ForeignKey("employees.id"), nullable=False)
    shop_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("shops.id"))
    employee_type_snapshot: Mapped[str | None] = mapped_column(String(20))

    # Inputs
    hours_worked: Mapped[float | None] = mapped_column(Numeric(6, 2))
    shop_revenue: Mapped[float | None] = mapped_column(Numeric(12, 2))

    # Calculated
    base_pay: Mapped[float | None] = mapped_column(Numeric(10, 2))
    overtime_hours: Mapped[float] = mapped_column(Numeric(6, 2), default=0, server_default="0")
    overtime_pay: Mapped[float] = mapped_column(Numeric(10, 2), default=0, server_default="0")
    underhours_deduction: Mapped[float] = mapped_column(Numeric(10, 2), default=0, server_default="0")
    revenue_bonus: Mapped[float] = mapped_column(Numeric(10, 2), default=0, server_default="0")
    advance_deduction: Mapped[float] = mapped_column(Numeric(10, 2), default=0, server_default="0")
    leave_settlement: Mapped[float] = mapped_column(Numeric(10, 2), default=0, server_default="0")
    is_final_month: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    gross_pay: Mapped[float | None] = mapped_column(Numeric(10, 2))

    is_manually_edited: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    notes: Mapped[str | None] = mapped_column(Text)
    calculated_at: Mapped[datetime | None] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    period: Mapped[PayrollPeriod] = relationship("PayrollPeriod", back_populates="records")
    employee: Mapped["Employee"] = relationship("Employee")  # type: ignore[name-defined]
