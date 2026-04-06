from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import get_db
from app.models.employee import Employee
from app.models.leave import AnnualLeaveBalance, AnnualLeaveTransaction
from app.schemas.leave import LeaveBalanceOut, LeaveTransactionCreate, LeaveTransactionOut
from app.services.leave_service import get_current_leave_balance, record_leave_taken, settle_annual_leave

router = APIRouter(tags=["leave"])


@router.get("/employees/{employee_id}/leave-balances", response_model=list[LeaveBalanceOut])
async def get_leave_balances(employee_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(AnnualLeaveBalance)
        .where(AnnualLeaveBalance.employee_id == employee_id)
        .order_by(AnnualLeaveBalance.leave_year_start.desc())
    )
    balances = result.scalars().all()
    return [LeaveBalanceOut.from_orm_with_remaining(b) for b in balances]


@router.get("/employees/{employee_id}/leave-transactions", response_model=list[LeaveTransactionOut])
async def get_leave_transactions(employee_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(AnnualLeaveTransaction)
        .where(AnnualLeaveTransaction.employee_id == employee_id)
        .order_by(AnnualLeaveTransaction.transaction_date.desc())
    )
    return result.scalars().all()


@router.post("/employees/{employee_id}/leave-transactions", response_model=LeaveTransactionOut, status_code=201)
async def add_leave_transaction(
    employee_id: int,
    body: LeaveTransactionCreate,
    db: AsyncSession = Depends(get_db),
):
    employee = await db.get(Employee, employee_id)
    if not employee:
        raise HTTPException(404, "Employee not found")
    tx = await record_leave_taken(
        db=db,
        employee=employee,
        days=body.days_delta,
        transaction_date=body.transaction_date,
        notes=body.notes,
    )
    await db.commit()
    await db.refresh(tx)
    return tx


@router.post("/employees/{employee_id}/leave-settlement")
async def trigger_leave_settlement(
    employee_id: int,
    db: AsyncSession = Depends(get_db),
):
    employee = await db.get(Employee, employee_id)
    if not employee:
        raise HTTPException(404, "Employee not found")
    if employee.employee_type == "PART_TIME":
        raise HTTPException(400, "Part-time employees do not have leave settlement")
    settlement_amount, tx = await settle_annual_leave(
        db=db,
        employee=employee,
        settlement_date=date.today(),
    )
    await db.commit()
    return {
        "settlement_amount": float(settlement_amount),
        "transaction_id": tx.id,
        "days_settled": float(tx.days_delta),
    }
