"""Integration tests for payroll period and record endpoints."""
import pytest
from httpx import AsyncClient

from app.models.company import Company
from app.models.employee import Employee


@pytest.mark.asyncio
async def test_create_period(client: AsyncClient, company: Company):
    resp = await client.post(
        f"/api/v1/companies/{company.id}/payroll-periods",
        json={"year": 2025, "month": 4},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["status"] == "DRAFT"
    assert data["year"] == 2025
    assert data["month"] == 4


@pytest.mark.asyncio
async def test_duplicate_period_409(client: AsyncClient, company: Company):
    await client.post(
        f"/api/v1/companies/{company.id}/payroll-periods",
        json={"year": 2025, "month": 5},
    )
    resp = await client.post(
        f"/api/v1/companies/{company.id}/payroll-periods",
        json={"year": 2025, "month": 5},
    )
    assert resp.status_code == 409


@pytest.mark.asyncio
async def test_status_transitions(client: AsyncClient, company: Company):
    resp = await client.post(
        f"/api/v1/companies/{company.id}/payroll-periods",
        json={"year": 2025, "month": 6},
    )
    pid = resp.json()["id"]

    # DRAFT → SUBMITTED
    resp = await client.patch(f"/api/v1/payroll-periods/{pid}", json={"status": "SUBMITTED"})
    assert resp.status_code == 200
    assert resp.json()["status"] == "SUBMITTED"

    # SUBMITTED → APPROVED
    resp = await client.patch(f"/api/v1/payroll-periods/{pid}", json={"status": "APPROVED"})
    assert resp.status_code == 200

    # APPROVED → LOCKED
    resp = await client.patch(f"/api/v1/payroll-periods/{pid}", json={"status": "LOCKED"})
    assert resp.status_code == 200
    assert resp.json()["status"] == "LOCKED"


@pytest.mark.asyncio
async def test_invalid_status_transition(client: AsyncClient, company: Company):
    resp = await client.post(
        f"/api/v1/companies/{company.id}/payroll-periods",
        json={"year": 2025, "month": 7},
    )
    pid = resp.json()["id"]
    # Cannot go DRAFT → APPROVED (skip SUBMITTED)
    resp = await client.patch(f"/api/v1/payroll-periods/{pid}", json={"status": "APPROVED"})
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_calculate_creates_records(
    client: AsyncClient,
    company: Company,
    fulltime_employee: Employee,
    min_wage,
):
    period_resp = await client.post(
        f"/api/v1/companies/{company.id}/payroll-periods",
        json={"year": 2025, "month": 8},
    )
    pid = period_resp.json()["id"]

    # Set hours via manual input
    await client.put(
        f"/api/v1/payroll-periods/{pid}/records/{fulltime_employee.id}",
        json={"hours_worked": "162.85"},
    )

    # But first create the record via calculate
    resp = await client.post(f"/api/v1/payroll-periods/{pid}/calculate")
    assert resp.status_code == 200
    records = resp.json()
    assert len(records) >= 1
    emp_record = next((r for r in records if r["employee_id"] == fulltime_employee.id), None)
    assert emp_record is not None
    assert emp_record["gross_pay"] is not None


@pytest.mark.asyncio
async def test_locked_period_rejects_edit(client: AsyncClient, company: Company):
    period_resp = await client.post(
        f"/api/v1/companies/{company.id}/payroll-periods",
        json={"year": 2025, "month": 9},
    )
    pid = period_resp.json()["id"]

    # Lock the period
    await client.patch(f"/api/v1/payroll-periods/{pid}", json={"status": "SUBMITTED"})
    await client.patch(f"/api/v1/payroll-periods/{pid}", json={"status": "APPROVED"})
    await client.patch(f"/api/v1/payroll-periods/{pid}", json={"status": "LOCKED"})

    # Try to recalculate — should fail
    resp = await client.post(f"/api/v1/payroll-periods/{pid}/calculate")
    assert resp.status_code == 409


@pytest.mark.asyncio
async def test_manual_override_sets_flag(
    client: AsyncClient,
    company: Company,
    fulltime_employee: Employee,
):
    period_resp = await client.post(
        f"/api/v1/companies/{company.id}/payroll-periods",
        json={"year": 2025, "month": 10},
    )
    pid = period_resp.json()["id"]

    # Calculate first to create records
    await client.post(f"/api/v1/payroll-periods/{pid}/calculate")

    # Override
    resp = await client.put(
        f"/api/v1/payroll-periods/{pid}/records/{fulltime_employee.id}",
        json={"gross_pay": "9999.00", "notes": "Manual adjustment"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["is_manually_edited"] is True
    assert data["notes"] == "Manual adjustment"


@pytest.mark.asyncio
async def test_export_returns_xlsx(client: AsyncClient, company: Company):
    period_resp = await client.post(
        f"/api/v1/companies/{company.id}/payroll-periods",
        json={"year": 2025, "month": 11},
    )
    pid = period_resp.json()["id"]

    resp = await client.get(f"/api/v1/payroll-periods/{pid}/export")
    assert resp.status_code == 200
    assert "spreadsheetml" in resp.headers["content-type"]
