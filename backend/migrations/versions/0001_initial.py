"""initial schema

Revision ID: 0001
Revises:
Create Date: 2026-04-05

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "companies",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("country", sa.String(100), server_default="UK"),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
    )

    op.create_table(
        "shops",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("company_id", sa.Integer(), sa.ForeignKey("companies.id"), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("location", sa.String(255)),
        sa.Column("is_active", sa.Boolean(), server_default="true"),
    )

    op.create_table(
        "employees",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("company_id", sa.Integer(), sa.ForeignKey("companies.id"), nullable=False),
        sa.Column("shop_id", sa.Integer(), sa.ForeignKey("shops.id")),
        sa.Column("first_name", sa.String(100), nullable=False),
        sa.Column("last_name", sa.String(100), nullable=False),
        sa.Column("employee_code", sa.String(50), unique=True, nullable=False),
        sa.Column("employee_type", sa.String(20), nullable=False),
        sa.Column("monthly_salary", sa.Numeric(10, 2)),
        sa.Column("hourly_rate", sa.Numeric(8, 2)),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date()),
        sa.Column("is_active", sa.Boolean(), server_default="true"),
        sa.Column("annual_leave_days", sa.Integer(), server_default="28"),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.func.now()),
    )

    op.create_table(
        "employee_shop_history",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("employee_id", sa.Integer(), sa.ForeignKey("employees.id"), nullable=False),
        sa.Column("shop_id", sa.Integer(), sa.ForeignKey("shops.id"), nullable=False),
        sa.Column("from_date", sa.Date(), nullable=False),
        sa.Column("to_date", sa.Date()),
    )

    op.create_table(
        "minimum_wage_rates",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("company_id", sa.Integer(), sa.ForeignKey("companies.id")),
        sa.Column("rate", sa.Numeric(8, 2), nullable=False),
        sa.Column("effective_from", sa.Date(), nullable=False),
        sa.Column("effective_to", sa.Date()),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
    )

    op.create_table(
        "revenue_bonus_thresholds",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("company_id", sa.Integer(), sa.ForeignKey("companies.id"), nullable=False),
        sa.Column("shop_id", sa.Integer(), sa.ForeignKey("shops.id")),
        sa.Column("revenue_threshold", sa.Numeric(12, 2), nullable=False),
        sa.Column("bonus_amount", sa.Numeric(10, 2), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default="true"),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
    )

    op.create_table(
        "standard_hours_config",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("company_id", sa.Integer(), sa.ForeignKey("companies.id"), nullable=False),
        sa.Column("standard_monthly_hours", sa.Numeric(6, 2), server_default="162.85"),
        sa.Column("annual_leave_days", sa.Integer(), server_default="28"),
        sa.Column("effective_from", sa.Date(), nullable=False),
    )

    op.create_table(
        "payroll_periods",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("company_id", sa.Integer(), sa.ForeignKey("companies.id"), nullable=False),
        sa.Column("year", sa.SmallInteger(), nullable=False),
        sa.Column("month", sa.SmallInteger(), nullable=False),
        sa.Column("status", sa.String(20), server_default="DRAFT"),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.func.now()),
        sa.UniqueConstraint("company_id", "year", "month", name="uq_payroll_period"),
    )

    op.create_table(
        "payroll_records",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("payroll_period_id", sa.Integer(), sa.ForeignKey("payroll_periods.id"), nullable=False),
        sa.Column("employee_id", sa.Integer(), sa.ForeignKey("employees.id"), nullable=False),
        sa.Column("shop_id", sa.Integer(), sa.ForeignKey("shops.id")),
        sa.Column("employee_type_snapshot", sa.String(20)),
        sa.Column("hours_worked", sa.Numeric(6, 2)),
        sa.Column("shop_revenue", sa.Numeric(12, 2)),
        sa.Column("base_pay", sa.Numeric(10, 2)),
        sa.Column("overtime_hours", sa.Numeric(6, 2), server_default="0"),
        sa.Column("overtime_pay", sa.Numeric(10, 2), server_default="0"),
        sa.Column("underhours_deduction", sa.Numeric(10, 2), server_default="0"),
        sa.Column("revenue_bonus", sa.Numeric(10, 2), server_default="0"),
        sa.Column("advance_deduction", sa.Numeric(10, 2), server_default="0"),
        sa.Column("leave_settlement", sa.Numeric(10, 2), server_default="0"),
        sa.Column("is_final_month", sa.Boolean(), server_default="false"),
        sa.Column("gross_pay", sa.Numeric(10, 2)),
        sa.Column("is_manually_edited", sa.Boolean(), server_default="false"),
        sa.Column("notes", sa.Text()),
        sa.Column("calculated_at", sa.DateTime()),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.func.now()),
        sa.UniqueConstraint("payroll_period_id", "employee_id", name="uq_payroll_record"),
    )

    op.create_table(
        "annual_leave_balances",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("employee_id", sa.Integer(), sa.ForeignKey("employees.id"), nullable=False),
        sa.Column("leave_year_start", sa.Date(), nullable=False),
        sa.Column("total_days", sa.Integer(), nullable=False),
        sa.Column("days_taken", sa.Numeric(5, 2), server_default="0"),
        sa.Column("days_settled", sa.Numeric(5, 2), server_default="0"),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.func.now()),
    )

    op.create_table(
        "annual_leave_transactions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("employee_id", sa.Integer(), sa.ForeignKey("employees.id"), nullable=False),
        sa.Column("balance_id", sa.Integer(), sa.ForeignKey("annual_leave_balances.id")),
        sa.Column("payroll_record_id", sa.Integer(), sa.ForeignKey("payroll_records.id")),
        sa.Column("transaction_date", sa.Date(), nullable=False),
        sa.Column("days_delta", sa.Numeric(5, 2), nullable=False),
        sa.Column("transaction_type", sa.String(30), nullable=False),
        sa.Column("notes", sa.Text()),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
    )

    op.create_table(
        "pay_advances",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("employee_id", sa.Integer(), sa.ForeignKey("employees.id"), nullable=False),
        sa.Column("advance_date", sa.Date(), nullable=False),
        sa.Column("amount", sa.Numeric(10, 2), nullable=False),
        sa.Column("amount_repaid", sa.Numeric(10, 2), server_default="0"),
        sa.Column("is_fully_repaid", sa.Boolean(), server_default="false"),
        sa.Column("notes", sa.Text()),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
    )

    op.create_table(
        "advance_repayments",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("advance_id", sa.Integer(), sa.ForeignKey("pay_advances.id"), nullable=False),
        sa.Column("payroll_record_id", sa.Integer(), sa.ForeignKey("payroll_records.id"), nullable=False),
        sa.Column("amount", sa.Numeric(10, 2), nullable=False),
        sa.Column("repayment_date", sa.Date(), nullable=False),
    )

    # Indexes for common queries
    op.create_index("ix_employees_company_id", "employees", ["company_id"])
    op.create_index("ix_employees_shop_id", "employees", ["shop_id"])
    op.create_index("ix_payroll_records_period_employee", "payroll_records", ["payroll_period_id", "employee_id"])
    op.create_index("ix_payroll_periods_company_year_month", "payroll_periods", ["company_id", "year", "month"])
    op.create_index("ix_minimum_wage_rates_effective_from", "minimum_wage_rates", ["effective_from"])
    op.create_index("ix_annual_leave_balances_employee", "annual_leave_balances", ["employee_id"])


def downgrade() -> None:
    op.drop_table("advance_repayments")
    op.drop_table("pay_advances")
    op.drop_table("annual_leave_transactions")
    op.drop_table("annual_leave_balances")
    op.drop_table("payroll_records")
    op.drop_table("payroll_periods")
    op.drop_table("standard_hours_config")
    op.drop_table("revenue_bonus_thresholds")
    op.drop_table("minimum_wage_rates")
    op.drop_table("employee_shop_history")
    op.drop_table("employees")
    op.drop_table("shops")
    op.drop_table("companies")
