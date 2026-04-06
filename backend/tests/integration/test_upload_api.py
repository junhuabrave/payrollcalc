"""Integration tests for spreadsheet upload endpoints."""
import io

import openpyxl
import pytest
from httpx import AsyncClient

from app.models.company import Company
from app.models.employee import Employee


def make_xlsx(rows: list[dict]) -> bytes:
    """Build a minimal .xlsx with the given rows."""
    wb = openpyxl.Workbook()
    ws = wb.active
    if rows:
        ws.append(list(rows[0].keys()))
        for row in rows:
            ws.append(list(row.values()))
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


@pytest.mark.asyncio
async def test_upload_valid_file(
    client: AsyncClient,
    company: Company,
    fulltime_employee: Employee,
):
    period_resp = await client.post(
        f"/api/v1/companies/{company.id}/payroll-periods",
        json={"year": 2025, "month": 3},
    )
    pid = period_resp.json()["id"]

    xlsx = make_xlsx([
        {"employee_code": fulltime_employee.employee_code, "hours_worked": 162.85, "shop_revenue": ""},
    ])
    resp = await client.post(
        f"/api/v1/payroll-periods/{pid}/upload",
        files={"file": ("payroll.xlsx", xlsx, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["total_rows"] == 1
    assert data["valid_rows"] == 1
    assert data["error_rows"] == 0
    assert data["rows"][0]["employee_id"] == fulltime_employee.id


@pytest.mark.asyncio
async def test_upload_unknown_employee_code(
    client: AsyncClient,
    company: Company,
    fulltime_employee: Employee,
):
    period_resp = await client.post(
        f"/api/v1/companies/{company.id}/payroll-periods",
        json={"year": 2025, "month": 2},
    )
    pid = period_resp.json()["id"]

    xlsx = make_xlsx([
        {"employee_code": "UNKNOWN999", "hours_worked": 100},
    ])
    resp = await client.post(
        f"/api/v1/payroll-periods/{pid}/upload",
        files={"file": ("payroll.xlsx", xlsx, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["error_rows"] == 1
    assert any("not found" in e for e in data["rows"][0]["errors"])


@pytest.mark.asyncio
async def test_upload_negative_hours_error(
    client: AsyncClient,
    company: Company,
    fulltime_employee: Employee,
):
    period_resp = await client.post(
        f"/api/v1/companies/{company.id}/payroll-periods",
        json={"year": 2025, "month": 1},
    )
    pid = period_resp.json()["id"]

    xlsx = make_xlsx([
        {"employee_code": fulltime_employee.employee_code, "hours_worked": -5},
    ])
    resp = await client.post(
        f"/api/v1/payroll-periods/{pid}/upload",
        files={"file": ("payroll.xlsx", xlsx, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    assert resp.status_code == 200
    assert resp.json()["rows"][0]["errors"] != []


@pytest.mark.asyncio
async def test_upload_to_locked_period_rejected(
    client: AsyncClient,
    company: Company,
    fulltime_employee: Employee,
):
    period_resp = await client.post(
        f"/api/v1/companies/{company.id}/payroll-periods",
        json={"year": 2024, "month": 12},
    )
    pid = period_resp.json()["id"]

    for status in ["SUBMITTED", "APPROVED", "LOCKED"]:
        await client.patch(f"/api/v1/payroll-periods/{pid}", json={"status": status})

    xlsx = make_xlsx([{"employee_code": fulltime_employee.employee_code, "hours_worked": 100}])
    resp = await client.post(
        f"/api/v1/payroll-periods/{pid}/upload",
        files={"file": ("payroll.xlsx", xlsx, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    assert resp.status_code == 409


@pytest.mark.asyncio
async def test_commit_after_preview_saves_records(
    client: AsyncClient,
    company: Company,
    fulltime_employee: Employee,
):
    period_resp = await client.post(
        f"/api/v1/companies/{company.id}/payroll-periods",
        json={"year": 2024, "month": 11},
    )
    pid = period_resp.json()["id"]

    xlsx = make_xlsx([
        {"employee_code": fulltime_employee.employee_code, "hours_worked": 150},
    ])
    preview_resp = await client.post(
        f"/api/v1/payroll-periods/{pid}/upload",
        files={"file": ("payroll.xlsx", xlsx, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    preview = preview_resp.json()

    commit_resp = await client.post(
        f"/api/v1/payroll-periods/{pid}/upload/commit",
        json={"rows": preview["rows"]},
    )
    assert commit_resp.status_code == 204

    records_resp = await client.get(f"/api/v1/payroll-periods/{pid}/records")
    records = records_resp.json()
    emp_rec = next((r for r in records if r["employee_id"] == fulltime_employee.id), None)
    assert emp_rec is not None
    assert float(emp_rec["hours_worked"]) == 150
