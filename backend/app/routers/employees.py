from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import get_db
from app.models.company import Company
from app.models.employee import Employee
from app.schemas.employee import EmployeeCreate, EmployeeOut, EmployeeUpdate, OffboardRequest
from app.services.leave_service import get_or_create_leave_balance, get_leave_year_start

router = APIRouter(tags=["employees"])


@router.get("/companies/{company_id}/employees", response_model=list[EmployeeOut])
async def list_employees(
    company_id: int,
    shop_id: int | None = Query(None),
    employee_type: str | None = Query(None),
    active_only: bool = Query(True),
    db: AsyncSession = Depends(get_db),
):
    q = select(Employee).where(Employee.company_id == company_id)
    if shop_id is not None:
        q = q.where(Employee.shop_id == shop_id)
    if employee_type is not None:
        q = q.where(Employee.employee_type == employee_type.upper())
    if active_only:
        q = q.where(Employee.is_active == True)  # noqa: E712
    result = await db.execute(q.order_by(Employee.last_name, Employee.first_name))
    return result.scalars().all()


@router.post("/companies/{company_id}/employees", response_model=EmployeeOut, status_code=201)
async def create_employee(
    company_id: int,
    body: EmployeeCreate,
    db: AsyncSession = Depends(get_db),
):
    company = await db.get(Company, company_id)
    if not company:
        raise HTTPException(404, "Company not found")

    employee = Employee(company_id=company_id, **body.model_dump())
    db.add(employee)
    await db.flush()

    # Create initial leave balance
    leave_year_start = get_leave_year_start(employee.start_date, employee.start_date)
    await get_or_create_leave_balance(db, employee, leave_year_start)

    await db.commit()
    await db.refresh(employee)
    return employee


@router.get("/employees/{employee_id}", response_model=EmployeeOut)
async def get_employee(employee_id: int, db: AsyncSession = Depends(get_db)):
    employee = await db.get(Employee, employee_id)
    if not employee:
        raise HTTPException(404, "Employee not found")
    return employee


@router.patch("/employees/{employee_id}", response_model=EmployeeOut)
async def update_employee(
    employee_id: int,
    body: EmployeeUpdate,
    db: AsyncSession = Depends(get_db),
):
    employee = await db.get(Employee, employee_id)
    if not employee:
        raise HTTPException(404, "Employee not found")
    for field, value in body.model_dump(exclude_none=True).items():
        setattr(employee, field, value)
    await db.commit()
    await db.refresh(employee)
    return employee


@router.post("/employees/{employee_id}/offboard", response_model=EmployeeOut)
async def offboard_employee(
    employee_id: int,
    body: OffboardRequest,
    db: AsyncSession = Depends(get_db),
):
    employee = await db.get(Employee, employee_id)
    if not employee:
        raise HTTPException(404, "Employee not found")
    employee.end_date = body.end_date
    employee.is_active = False
    await db.commit()
    await db.refresh(employee)
    return employee
