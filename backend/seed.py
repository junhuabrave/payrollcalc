"""Seed initial data: 1 company, 5 shops, current UK minimum wage."""
import asyncio
from datetime import date

from sqlalchemy import text

from app.database import AsyncSessionLocal, engine
from app.models import Company, MinimumWageRate, Shop, StandardHoursConfig


async def seed():
    async with AsyncSessionLocal() as session:
        # Check if already seeded
        result = await session.execute(text("SELECT COUNT(*) FROM companies"))
        count = result.scalar()
        if count and count > 0:
            print("Already seeded, skipping.")
            return

        company = Company(name="My Retail Ltd", country="UK")
        session.add(company)
        await session.flush()

        shops = [
            Shop(company_id=company.id, name="Shop 1 - Oxford Street", location="London", is_active=True),
            Shop(company_id=company.id, name="Shop 2 - Camden", location="London", is_active=True),
            Shop(company_id=company.id, name="Shop 3 - Shoreditch", location="London", is_active=True),
            Shop(company_id=company.id, name="Shop 4 - Canary Wharf", location="London", is_active=True),
            Shop(company_id=company.id, name="Shop 5 - Brixton", location="London", is_active=True),
        ]
        session.add_all(shops)

        # UK minimum wage: £12.30/hr from April 2024, £12.21/hr from April 2025
        # (Note: rates are illustrative — update as needed)
        wage_2024 = MinimumWageRate(
            company_id=None,
            rate=12.00,
            effective_from=date(2024, 4, 1),
            effective_to=date(2025, 3, 31),
        )
        wage_2025 = MinimumWageRate(
            company_id=None,
            rate=12.21,
            effective_from=date(2025, 4, 1),
            effective_to=date(2026, 3, 31),
        )
        wage_2026 = MinimumWageRate(
            company_id=None,
            rate=12.21,
            effective_from=date(2026, 4, 1),
            effective_to=None,
        )
        session.add_all([wage_2024, wage_2025, wage_2026])

        await session.flush()

        std_config = StandardHoursConfig(
            company_id=company.id,
            standard_monthly_hours=162.85,
            annual_leave_days=28,
            effective_from=date(2024, 1, 1),
        )
        session.add(std_config)

        await session.commit()
        print(f"Seeded: company id={company.id}, 5 shops, min wage rates.")


if __name__ == "__main__":
    asyncio.run(seed())
