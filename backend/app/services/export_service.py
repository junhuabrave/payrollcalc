"""Export payroll period to Excel."""
import io
from decimal import Decimal

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.employee import Employee
from app.models.payroll import PayrollPeriod, PayrollRecord
from app.models.company import Shop

HEADER_FILL = PatternFill("solid", fgColor="2563EB")
HEADER_FONT = Font(color="FFFFFF", bold=True)

COLUMNS = [
    ("Employee Code", 15),
    ("Name", 25),
    ("Type", 12),
    ("Shop", 20),
    ("Hours Worked", 14),
    ("Base Pay", 12),
    ("Overtime Hours", 14),
    ("Overtime Pay", 12),
    ("Underhours Deduction", 20),
    ("Revenue Bonus", 14),
    ("Advance Deduction", 18),
    ("Leave Settlement", 16),
    ("Gross Pay", 12),
    ("Notes", 30),
]


async def export_payroll_period(db: AsyncSession, period: PayrollPeriod) -> bytes:
    result = await db.execute(
        select(PayrollRecord)
        .where(PayrollRecord.payroll_period_id == period.id)
        .order_by(PayrollRecord.employee_id)
    )
    records = result.scalars().all()

    emp_ids = [r.employee_id for r in records]
    emp_result = await db.execute(select(Employee).where(Employee.id.in_(emp_ids)))
    employees = {e.id: e for e in emp_result.scalars().all()}

    shop_ids = [e.shop_id for e in employees.values() if e.shop_id]
    shop_result = await db.execute(select(Shop).where(Shop.id.in_(shop_ids)))
    shops = {s.id: s for s in shop_result.scalars().all()}

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = f"Payroll {period.year}-{period.month:02d}"

    # Header row
    for col_idx, (col_name, col_width) in enumerate(COLUMNS, start=1):
        cell = ws.cell(row=1, column=col_idx, value=col_name)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center")
        ws.column_dimensions[get_column_letter(col_idx)].width = col_width

    # Data rows
    for row_idx, rec in enumerate(records, start=2):
        emp = employees.get(rec.employee_id)
        shop = shops.get(emp.shop_id) if emp and emp.shop_id else None

        ws.cell(row=row_idx, column=1, value=emp.employee_code if emp else "")
        ws.cell(row=row_idx, column=2, value=f"{emp.first_name} {emp.last_name}" if emp else "")
        ws.cell(row=row_idx, column=3, value=rec.employee_type_snapshot or "")
        ws.cell(row=row_idx, column=4, value=shop.name if shop else "")
        ws.cell(row=row_idx, column=5, value=float(rec.hours_worked or 0))
        ws.cell(row=row_idx, column=6, value=float(rec.base_pay or 0))
        ws.cell(row=row_idx, column=7, value=float(rec.overtime_hours or 0))
        ws.cell(row=row_idx, column=8, value=float(rec.overtime_pay or 0))
        ws.cell(row=row_idx, column=9, value=float(rec.underhours_deduction or 0))
        ws.cell(row=row_idx, column=10, value=float(rec.revenue_bonus or 0))
        ws.cell(row=row_idx, column=11, value=float(rec.advance_deduction or 0))
        ws.cell(row=row_idx, column=12, value=float(rec.leave_settlement or 0))
        ws.cell(row=row_idx, column=13, value=float(rec.gross_pay or 0))
        ws.cell(row=row_idx, column=14, value=rec.notes or "")

        # Format currency columns
        for col in [6, 8, 9, 10, 11, 12, 13]:
            ws.cell(row=row_idx, column=col).number_format = '£#,##0.00'

    # Totals row
    total_row = len(records) + 2
    ws.cell(row=total_row, column=1, value="TOTALS").font = Font(bold=True)
    currency_cols = {6: "base_pay", 8: "overtime_pay", 9: "underhours_deduction",
                     10: "revenue_bonus", 11: "advance_deduction", 12: "leave_settlement", 13: "gross_pay"}
    for col, attr in currency_cols.items():
        total = sum(float(getattr(r, attr) or 0) for r in records)
        cell = ws.cell(row=total_row, column=col, value=total)
        cell.font = Font(bold=True)
        cell.number_format = '£#,##0.00'

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
