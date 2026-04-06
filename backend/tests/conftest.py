"""
Shared pytest fixtures for integration tests.

Uses an in-memory SQLite DB for speed.
Set TEST_DATABASE_URL env var to use a real Postgres instance.
"""
import os
from collections.abc import AsyncGenerator
from datetime import date

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.database import Base
from app.deps import get_db
from app.main import app
from app.models.company import Company, Shop
from app.models.config import MinimumWageRate
from app.models.employee import Employee

TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "sqlite+aiosqlite:///:memory:",
)


@pytest_asyncio.fixture(scope="session")
async def test_engine():
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture
async def db_session(test_engine) -> AsyncGenerator[AsyncSession, None]:
    session_factory = async_sessionmaker(test_engine, expire_on_commit=False)
    async with session_factory() as session:
        yield session
        await session.rollback()


@pytest_asyncio.fixture
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c
    app.dependency_overrides.clear()


# --- Data factories ---

@pytest_asyncio.fixture
async def company(db_session: AsyncSession) -> Company:
    c = Company(name="Test Co", country="UK")
    db_session.add(c)
    await db_session.flush()
    return c


@pytest_asyncio.fixture
async def shop(db_session: AsyncSession, company: Company) -> Shop:
    s = Shop(company_id=company.id, name="Main Shop", location="London")
    db_session.add(s)
    await db_session.flush()
    return s


@pytest_asyncio.fixture
async def min_wage(db_session: AsyncSession) -> MinimumWageRate:
    r = MinimumWageRate(company_id=None, rate=12.21, effective_from=date(2025, 4, 1))
    db_session.add(r)
    await db_session.flush()
    return r


@pytest_asyncio.fixture
async def fulltime_employee(db_session: AsyncSession, company: Company, shop: Shop) -> Employee:
    e = Employee(
        company_id=company.id,
        shop_id=shop.id,
        first_name="Alice",
        last_name="Smith",
        employee_code="EMP001",
        employee_type="FULL_TIME",
        monthly_salary=3000,
        start_date=date(2024, 1, 1),
        annual_leave_days=28,
    )
    db_session.add(e)
    await db_session.flush()
    return e


@pytest_asyncio.fixture
async def parttime_employee(db_session: AsyncSession, company: Company, shop: Shop) -> Employee:
    e = Employee(
        company_id=company.id,
        shop_id=shop.id,
        first_name="Bob",
        last_name="Jones",
        employee_code="EMP002",
        employee_type="PART_TIME",
        hourly_rate=15.00,
        start_date=date(2024, 3, 1),
        annual_leave_days=28,
    )
    db_session.add(e)
    await db_session.flush()
    return e
