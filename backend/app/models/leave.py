from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class AnnualLeaveBalance(Base):
    __tablename__ = "annual_leave_balances"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    employee_id: Mapped[int] = mapped_column(Integer, ForeignKey("employees.id"), nullable=False)
    leave_year_start: Mapped[date] = mapped_column(Date, nullable=False)
    total_days: Mapped[int] = mapped_column(Integer, nullable=False)
    days_taken: Mapped[float] = mapped_column(Numeric(5, 2), default=0, server_default="0")
    days_settled: Mapped[float] = mapped_column(Numeric(5, 2), default=0, server_default="0")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    employee: Mapped["Employee"] = relationship("Employee", back_populates="leave_balances")  # type: ignore[name-defined]
    transactions: Mapped[list["AnnualLeaveTransaction"]] = relationship("AnnualLeaveTransaction", back_populates="balance", foreign_keys="AnnualLeaveTransaction.balance_id")


class AnnualLeaveTransaction(Base):
    __tablename__ = "annual_leave_transactions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    employee_id: Mapped[int] = mapped_column(Integer, ForeignKey("employees.id"), nullable=False)
    balance_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("annual_leave_balances.id"))
    payroll_record_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("payroll_records.id"))
    transaction_date: Mapped[date] = mapped_column(Date, nullable=False)
    days_delta: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    # TAKEN, SETTLEMENT_PAYOUT, SETTLEMENT_DEDUCTION, MANUAL
    transaction_type: Mapped[str] = mapped_column(String(30), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    employee: Mapped["Employee"] = relationship("Employee")  # type: ignore[name-defined]
    balance: Mapped[AnnualLeaveBalance | None] = relationship("AnnualLeaveBalance", back_populates="transactions", foreign_keys=[balance_id])
