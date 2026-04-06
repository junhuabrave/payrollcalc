from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import get_db
from app.models.advance import PayAdvance
from app.models.employee import Employee
from app.schemas.advance import AdvanceCreate, AdvanceOut, AdvanceUpdate

router = APIRouter(tags=["advances"])


@router.get("/employees/{employee_id}/advances", response_model=list[AdvanceOut])
async def list_advances(employee_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(PayAdvance)
        .where(PayAdvance.employee_id == employee_id)
        .order_by(PayAdvance.advance_date.desc())
    )
    return result.scalars().all()


@router.post("/employees/{employee_id}/advances", response_model=AdvanceOut, status_code=201)
async def create_advance(
    employee_id: int,
    body: AdvanceCreate,
    db: AsyncSession = Depends(get_db),
):
    employee = await db.get(Employee, employee_id)
    if not employee:
        raise HTTPException(404, "Employee not found")
    advance = PayAdvance(employee_id=employee_id, **body.model_dump())
    db.add(advance)
    await db.commit()
    await db.refresh(advance)
    return advance


@router.patch("/advances/{advance_id}", response_model=AdvanceOut)
async def update_advance(
    advance_id: int,
    body: AdvanceUpdate,
    db: AsyncSession = Depends(get_db),
):
    advance = await db.get(PayAdvance, advance_id)
    if not advance:
        raise HTTPException(404, "Advance not found")
    for field, value in body.model_dump(exclude_none=True).items():
        setattr(advance, field, value)
    await db.commit()
    await db.refresh(advance)
    return advance
