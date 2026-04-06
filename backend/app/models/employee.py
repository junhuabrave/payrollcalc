from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Employee(Base):
    __tablename__ = "employees"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    company_id: Mapped[int] = mapped_column(Integer, ForeignKey("companies.id"), nullable=False)
    shop_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("shops.id"))
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    employee_code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    # FULL_TIME, PART_TIME, MANAGER
    employee_type: Mapped[str] = mapped_column(String(20), nullable=False)
    monthly_salary: Mapped[float | None] = mapped_column(Numeric(10, 2))
    hourly_rate: Mapped[float | None] = mapped_column(Numeric(8, 2))
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date | None] = mapped_column(Date)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    annual_leave_days: Mapped[int] = mapped_column(Integer, default=28, server_default="28")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    company: Mapped["Company"] = relationship("Company", back_populates="employees")  # type: ignore[name-defined]
    shop: Mapped["Shop"] = relationship("Shop", back_populates="employees")  # type: ignore[name-defined]
    shop_history: Mapped[list["EmployeeShopHistory"]] = relationship("EmployeeShopHistory", back_populates="employee")
    leave_balances: Mapped[list["AnnualLeaveBalance"]] = relationship("AnnualLeaveBalance", back_populates="employee")  # type: ignore[name-defined]
    advances: Mapped[list["PayAdvance"]] = relationship("PayAdvance", back_populates="employee")  # type: ignore[name-defined]


class EmployeeShopHistory(Base):
    __tablename__ = "employee_shop_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    employee_id: Mapped[int] = mapped_column(Integer, ForeignKey("employees.id"), nullable=False)
    shop_id: Mapped[int] = mapped_column(Integer, ForeignKey("shops.id"), nullable=False)
    from_date: Mapped[date] = mapped_column(Date, nullable=False)
    to_date: Mapped[date | None] = mapped_column(Date)

    employee: Mapped[Employee] = relationship("Employee", back_populates="shop_history")
