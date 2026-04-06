from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Company(Base):
    __tablename__ = "companies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    country: Mapped[str] = mapped_column(String(100), default="UK", server_default="UK")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    shops: Mapped[list["Shop"]] = relationship("Shop", back_populates="company")
    employees: Mapped[list["Employee"]] = relationship("Employee", back_populates="company")  # type: ignore[name-defined]


class Shop(Base):
    __tablename__ = "shops"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    company_id: Mapped[int] = mapped_column(Integer, ForeignKey("companies.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    location: Mapped[str | None] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")

    company: Mapped[Company] = relationship("Company", back_populates="shops")
    employees: Mapped[list["Employee"]] = relationship("Employee", back_populates="shop")  # type: ignore[name-defined]
