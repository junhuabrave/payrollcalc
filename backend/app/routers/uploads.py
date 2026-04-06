import io
from decimal import Decimal
from datetime import datetime

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from fastapi import APIRouter, Depends, HTTPException, UploadFile
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import get_db
from app.models.employee import Employee
from app.models.payroll import PayrollPeriod, PayrollRecord
from app.schemas.upload import UploadCommitRequest, UploadPreviewResponse
from app.services.upload_service import parse_and_validate_upload

router = APIRouter(tags=["uploads"])


@router.post("/payroll-periods/{period_id}/upload", response_model=UploadPreviewResponse)
async def upload_spreadsheet(
    period_id: int,
    file: UploadFile,
    db: AsyncSession = Depends(get_db),
):
    period = await db.get(PayrollPeriod, period_id)
    if not period:
        raise HTTPException(404, "Period not found")
    if period.status == "LOCKED":
        raise HTTPException(409, "Cannot upload to a LOCKED period")

    contents = await file.read()
    preview = await parse_and_validate_upload(
        db=db,
        company_id=period.company_id,
        file_bytes=contents,
        filename=file.filename or "upload.xlsx",
    )
    return preview


@router.post("/payroll-periods/{period_id}/upload/commit", status_code=204)
async def commit_upload(
    period_id: int,
    body: UploadCommitRequest,
    db: AsyncSession = Depends(get_db),
):
    period = await db.get(PayrollPeriod, period_id)
    if not period:
        raise HTTPException(404, "Period not found")
    if period.status == "LOCKED":
        raise HTTPException(409, "Cannot upload to a LOCKED period")

    for row in body.rows:
        if row.errors or row.employee_id is None or row.hours_worked is None:
            continue

        existing_result = await db.execute(
            select(PayrollRecord).where(
                PayrollRecord.payroll_period_id == period_id,
                PayrollRecord.employee_id == row.employee_id,
            )
        )
        existing = existing_result.scalar_one_or_none()

        if existing:
            existing.hours_worked = row.hours_worked
            if row.shop_revenue is not None:
                existing.shop_revenue = row.shop_revenue
        else:
            record = PayrollRecord(
                payroll_period_id=period_id,
                employee_id=row.employee_id,
                hours_worked=row.hours_worked,
                shop_revenue=row.shop_revenue,
            )
            db.add(record)

    await db.commit()


@router.get("/payroll-periods/{period_id}/upload/template")
async def download_upload_template(
    period_id: int,
    db: AsyncSession = Depends(get_db),
):
    """
    Download a pre-filled Excel template for this period.
    Contains one row per active employee with their code, name, type,
    and empty input columns (hours_worked, shop_revenue).
    Managers get a note in the shop_revenue column.
    """
    period = await db.get(PayrollPeriod, period_id)
    if not period:
        raise HTTPException(404, "Period not found")

    # Fetch all active employees for this company
    result = await db.execute(
        select(Employee)
        .where(
            Employee.company_id == period.company_id,
            Employee.is_active == True,  # noqa: E712
        )
        .order_by(Employee.last_name, Employee.first_name)
    )
    employees = result.scalars().all()

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = f"Payroll {period.year}-{period.month:02d}"

    # ── Styles ──────────────────────────────────────────────────────────────
    HEADER_FILL = PatternFill("solid", fgColor="1E3A5F")
    HEADER_FONT = Font(color="FFFFFF", bold=True, size=10)
    INFO_FILL   = PatternFill("solid", fgColor="EFF6FF")
    INFO_FONT   = Font(color="1E40AF", italic=True, size=9)
    REQ_FILL    = PatternFill("solid", fgColor="FEF9C3")   # yellow — required input
    OPT_FILL    = PatternFill("solid", fgColor="F0FDF4")   # green  — optional input
    LOCK_FILL   = PatternFill("solid", fgColor="F3F4F6")   # grey   — read-only
    LOCK_FONT   = Font(color="6B7280", size=10)

    # ── Instructions row ────────────────────────────────────────────────────
    ws.merge_cells("A1:F1")
    inst = ws["A1"]
    inst.value = (
        f"Payroll Input Template  ·  "
        f"{period.year}-{period.month:02d}  ·  "
        "Fill in HOURS WORKED for every employee. "
        "For MANAGER rows, also fill SHOP REVENUE (monthly £). "
        "Do NOT edit employee_code or the grey columns."
    )
    inst.fill = INFO_FILL
    inst.font = INFO_FONT
    inst.alignment = Alignment(wrap_text=True, vertical="center")
    ws.row_dimensions[1].height = 30

    # ── Column header row ───────────────────────────────────────────────────
    # Col 4 = DAYS WORKED  (FT / Manager only)
    # Col 5 = HOURS WORKED (Part-time only)
    # Col 6 = SHOP REVENUE (Manager only)
    # Col 7 = NOTES
    COLUMNS = [
        (18, "CODE",            "Required — do not edit"),
        (24, "NAME",            "Read-only"),
        (14, "TYPE",            "Read-only"),
        (14, "DAYS WORKED",     "Full-time & Manager (e.g. 21)"),
        (14, "HOURS WORKED",    "Part-time only (e.g. 40.00)"),
        (18, "SHOP REVENUE £",  "Managers only (monthly revenue)"),
        (28, "NOTES",           "Optional free text"),
    ]

    for col_idx, (width, header, note) in enumerate(COLUMNS, start=1):
        hdr = ws.cell(row=2, column=col_idx, value=header)
        hdr.fill = HEADER_FILL
        hdr.font = HEADER_FONT
        hdr.alignment = Alignment(horizontal="center")
        ws.column_dimensions[get_column_letter(col_idx)].width = width

        sub = ws.cell(row=3, column=col_idx, value=note)
        sub.fill = INFO_FILL
        sub.font = INFO_FONT
        sub.alignment = Alignment(horizontal="center")

    ws.row_dimensions[2].height = 18
    ws.row_dimensions[3].height = 14

    # ── Data rows ───────────────────────────────────────────────────────────
    for row_idx, emp in enumerate(employees, start=4):
        is_manager = emp.employee_type == "MANAGER"
        is_fulltime = emp.employee_type == "FULL_TIME"
        is_parttime = emp.employee_type == "PART_TIME"
        type_label = emp.employee_type.replace("_", " ").title()

        # Col 1 — employee_code (locked)
        c = ws.cell(row=row_idx, column=1, value=emp.employee_code)
        c.fill = LOCK_FILL; c.font = Font(name="Courier New", size=10, color="374151")

        # Col 2 — employee_name (locked)
        c = ws.cell(row=row_idx, column=2, value=f"{emp.first_name} {emp.last_name}")
        c.fill = LOCK_FILL; c.font = LOCK_FONT

        # Col 3 — employee_type (locked)
        c = ws.cell(row=row_idx, column=3, value=type_label)
        c.fill = LOCK_FILL; c.font = LOCK_FONT
        c.alignment = Alignment(horizontal="center")

        # Col 4 — days_worked (FT/Manager = yellow input; PT = grey N/A)
        c = ws.cell(row=row_idx, column=4, value=None)
        if is_fulltime or is_manager:
            c.fill = REQ_FILL
            c.number_format = "0.0"
        else:
            c.fill = LOCK_FILL; c.font = LOCK_FONT; c.value = "N/A"

        # Col 5 — hours_worked (PT = yellow input; FT/Manager = grey N/A)
        c = ws.cell(row=row_idx, column=5, value=None)
        if is_parttime:
            c.fill = REQ_FILL
            c.number_format = "0.00"
        else:
            c.fill = LOCK_FILL; c.font = LOCK_FONT; c.value = "N/A"

        # Col 6 — shop_revenue (Manager = green input; others = grey N/A)
        c = ws.cell(row=row_idx, column=6, value=None)
        c.fill = OPT_FILL if is_manager else LOCK_FILL
        c.number_format = '#,##0.00'
        if not is_manager:
            c.value = "N/A"; c.font = LOCK_FONT

        # Col 7 — notes (always open)
        ws.cell(row=row_idx, column=7, value=None)

    # ── Legend below data ───────────────────────────────────────────────────
    legend_row = len(employees) + 5
    ws.cell(row=legend_row, column=1, value="LEGEND").font = Font(bold=True, size=9)
    legends = [
        (REQ_FILL, "Yellow = required input  (Days for FT/Manager · Hours for Part-time)"),
        (OPT_FILL, "Green  = required for Managers (Shop Revenue)"),
        (LOCK_FILL, "Grey   = read-only, do not edit / N/A for this employee type"),
    ]
    for i, (fill, text) in enumerate(legends, start=legend_row + 1):
        c = ws.cell(row=i, column=1, value=f"  {text}")
        c.fill = fill
        c.font = Font(size=9)

    # Freeze header rows
    ws.freeze_panes = "A4"

    buf = io.BytesIO()
    wb.save(buf)
    filename = f"payroll_template_{period.year}_{period.month:02d}.xlsx"
    return Response(
        content=buf.getvalue(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
