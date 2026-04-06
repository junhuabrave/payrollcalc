"""Integration tests for employee endpoints."""
import pytest
from httpx import AsyncClient

from app.models.company import Company, Shop
from app.models.leave import AnnualLeaveBalance


@pytest.mark.asyncio
async def test_list_employees_empty(client: AsyncClient, company: Company):
    resp = await client.get(f"/api/v1/companies/{company.id}/employees")
    assert resp.status_code == 200
    assert resp.json() == []


@pytest.mark.asyncio
async def test_create_fulltime_employee_creates_leave_balance(
    client: AsyncClient, company: Company, shop: Shop, db_session
):
    payload = {
        "shop_id": shop.id,
        "first_name": "Carol",
        "last_name": "White",
        "employee_code": "T001",
        "employee_type": "FULL_TIME",
        "monthly_salary": "2800.00",
        "start_date": "2024-03-01",
        "annual_leave_days": 28,
    }
    resp = await client.post(f"/api/v1/companies/{company.id}/employees", json=payload)
    assert resp.status_code == 201
    data = resp.json()
    assert data["employee_type"] == "FULL_TIME"
    assert data["monthly_salary"] == "2800.00"

    # Leave balance should have been created
    from sqlalchemy import select
    result = await db_session.execute(
        select(AnnualLeaveBalance).where(AnnualLeaveBalance.employee_id == data["id"])
    )
    balance = result.scalar_one_or_none()
    assert balance is not None
    assert balance.total_days == 28


@pytest.mark.asyncio
async def test_create_fulltime_requires_salary(client: AsyncClient, company: Company, shop: Shop):
    payload = {
        "shop_id": shop.id,
        "first_name": "Dave",
        "last_name": "Brown",
        "employee_code": "T002",
        "employee_type": "FULL_TIME",
        "start_date": "2024-03-01",
    }
    resp = await client.post(f"/api/v1/companies/{company.id}/employees", json=payload)
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_filter_employees_by_shop(
    client: AsyncClient, company: Company, fulltime_employee, parttime_employee
):
    resp = await client.get(
        f"/api/v1/companies/{company.id}/employees",
        params={"shop_id": fulltime_employee.shop_id},
    )
    assert resp.status_code == 200
    ids = [e["id"] for e in resp.json()]
    assert fulltime_employee.id in ids


@pytest.mark.asyncio
async def test_offboard_employee(client: AsyncClient, fulltime_employee):
    resp = await client.post(
        f"/api/v1/employees/{fulltime_employee.id}/offboard",
        json={"end_date": "2025-06-30"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["end_date"] == "2025-06-30"
    assert data["is_active"] is False


@pytest.mark.asyncio
async def test_update_employee_hourly_rate(client: AsyncClient, parttime_employee):
    resp = await client.patch(
        f"/api/v1/employees/{parttime_employee.id}",
        json={"hourly_rate": "16.50"},
    )
    assert resp.status_code == 200
    assert resp.json()["hourly_rate"] == "16.50"


@pytest.mark.asyncio
async def test_get_unknown_employee_404(client: AsyncClient):
    resp = await client.get("/api/v1/employees/99999")
    assert resp.status_code == 404
