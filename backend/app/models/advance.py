from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, Numeric, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class PayAdvance(Base):
    __tablename__ = "pay_advances"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    employee_id: Mapped[int] = mapped_column(Integer, ForeignKey("employees.id"), nullable=False)
    advance_date: Mapped[date] = mapped_column(Date, nullable=False)
    amount: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    amount_repaid: Mapped[float] = mapped_column(Numeric(10, 2), default=0, server_default="0")
    is_fully_repaid: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    employee: Mapped["Employee"] = relationship("Employee", back_populates="advances")  # type: ignore[name-defined]
    repayments: Mapped[list["AdvanceRepayment"]] = relationship("AdvanceRepayment", back_populates="advance")


class AdvanceRepayment(Base):
    __tablename__ = "advance_repayments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    advance_id: Mapped[int] = mapped_column(Integer, ForeignKey("pay_advances.id"), nullable=False)
    payroll_record_id: Mapped[int] = mapped_column(Integer, ForeignKey("payroll_records.id"), nullable=False)
    amount: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    repayment_date: Mapped[date] = mapped_column(Date, nullable=False)

    advance: Mapped[PayAdvance] = relationship("PayAdvance", back_populates="repayments")
