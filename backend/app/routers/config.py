from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import get_db
from app.models.company import Company
from app.models.config import MinimumWageRate, RevenueBonusThreshold
from app.schemas.config import (
    BonusThresholdCreate,
    BonusThresholdOut,
    BonusThresholdUpdate,
    MinWageCreate,
    MinWageOut,
)

router = APIRouter(tags=["config"])


@router.get("/companies/{company_id}/config/minimum-wage", response_model=list[MinWageOut])
async def list_min_wages(company_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(MinimumWageRate)
        .where(
            (MinimumWageRate.company_id == company_id) | (MinimumWageRate.company_id.is_(None))
        )
        .order_by(MinimumWageRate.effective_from.desc())
    )
    return result.scalars().all()


@router.post("/companies/{company_id}/config/minimum-wage", response_model=MinWageOut, status_code=201)
async def create_min_wage(
    company_id: int,
    body: MinWageCreate,
    db: AsyncSession = Depends(get_db),
):
    company = await db.get(Company, company_id)
    if not company:
        raise HTTPException(404, "Company not found")
    rate = MinimumWageRate(company_id=company_id, **body.model_dump())
    db.add(rate)
    await db.commit()
    await db.refresh(rate)
    return rate


@router.get("/companies/{company_id}/config/bonus-thresholds", response_model=list[BonusThresholdOut])
async def list_bonus_thresholds(company_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(RevenueBonusThreshold)
        .where(RevenueBonusThreshold.company_id == company_id)
        .order_by(RevenueBonusThreshold.shop_id.nullsfirst(), RevenueBonusThreshold.revenue_threshold)
    )
    return result.scalars().all()


@router.post("/companies/{company_id}/config/bonus-thresholds", response_model=BonusThresholdOut, status_code=201)
async def create_bonus_threshold(
    company_id: int,
    body: BonusThresholdCreate,
    db: AsyncSession = Depends(get_db),
):
    company = await db.get(Company, company_id)
    if not company:
        raise HTTPException(404, "Company not found")
    threshold = RevenueBonusThreshold(company_id=company_id, **body.model_dump())
    db.add(threshold)
    await db.commit()
    await db.refresh(threshold)
    return threshold


@router.patch("/companies/{company_id}/config/bonus-thresholds/{threshold_id}", response_model=BonusThresholdOut)
async def update_bonus_threshold(
    company_id: int,
    threshold_id: int,
    body: BonusThresholdUpdate,
    db: AsyncSession = Depends(get_db),
):
    threshold = await db.get(RevenueBonusThreshold, threshold_id)
    if not threshold or threshold.company_id != company_id:
        raise HTTPException(404, "Threshold not found")
    for field, value in body.model_dump(exclude_none=True).items():
        setattr(threshold, field, value)
    await db.commit()
    await db.refresh(threshold)
    return threshold


@router.delete("/companies/{company_id}/config/bonus-thresholds/{threshold_id}", status_code=204)
async def delete_bonus_threshold(
    company_id: int,
    threshold_id: int,
    db: AsyncSession = Depends(get_db),
):
    threshold = await db.get(RevenueBonusThreshold, threshold_id)
    if not threshold or threshold.company_id != company_id:
        raise HTTPException(404, "Threshold not found")
    await db.delete(threshold)
    await db.commit()
