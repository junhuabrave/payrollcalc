"""Integration tests for annual leave endpoints."""
import pytest
from httpx import AsyncClient

from app.models.company import Company
from app.models.employee import Employee
from app.models.leave import AnnualLeaveBalance


@pytest.mark.asyncio
async def test_get_leave_balances(
    client: AsyncClient,
    company: Company,
    fulltime_employee: Employee,
    db_session,
):
    # Create a leave balance manually
    balance = AnnualLeaveBalance(
        employee_id=fulltime_employee.id,
        leave_year_start="2024-01-01",
        total_days=28,
    )
    db_session.add(balance)
    await db_session.flush()

    resp = await client.get(f"/api/v1/employees/{fulltime_employee.id}/leave-balances")
    assert resp.status_code == 200
    assert len(resp.json()) >= 1


@pytest.mark.asyncio
async def test_add_leave_transaction(
    client: AsyncClient,
    company: Company,
    fulltime_employee: Employee,
    db_session,
):
    # Ensure balance exists
    balance = AnnualLeaveBalance(
        employee_id=fulltime_employee.id,
        leave_year_start="2024-01-01",
        total_days=28,
    )
    db_session.add(balance)
    await db_session.flush()

    resp = await client.post(
        f"/api/v1/employees/{fulltime_employee.id}/leave-transactions",
        json={
            "transaction_date": "2024-03-15",
            "days_delta": "2",
            "transaction_type": "TAKEN",
            "notes": "Holiday",
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["transaction_type"] == "TAKEN"


@pytest.mark.asyncio
async def test_get_transactions_ordered_desc(
    client: AsyncClient,
    fulltime_employee: Employee,
    db_session,
):
    from app.models.leave import AnnualLeaveTransaction
    from datetime import date

    balance = AnnualLeaveBalance(
        employee_id=fulltime_employee.id,
        leave_year_start=date(2024, 1, 1),
        total_days=28,
    )
    db_session.add(balance)
    await db_session.flush()

    for day in [5, 10, 20]:
        tx = AnnualLeaveTransaction(
            employee_id=fulltime_employee.id,
            balance_id=balance.id,
            transaction_date=date(2024, 3, day),
            days_delta=-1,
            transaction_type="TAKEN",
        )
        db_session.add(tx)
    await db_session.flush()

    resp = await client.get(f"/api/v1/employees/{fulltime_employee.id}/leave-transactions")
    assert resp.status_code == 200
    dates = [t["transaction_date"] for t in resp.json()]
    assert dates == sorted(dates, reverse=True)


@pytest.mark.asyncio
async def test_parttime_employee_cannot_trigger_settlement(
    client: AsyncClient,
    parttime_employee: Employee,
):
    resp = await client.post(f"/api/v1/employees/{parttime_employee.id}/leave-settlement")
    assert resp.status_code == 400
