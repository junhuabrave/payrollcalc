from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import get_db
from app.models.company import Company, Shop
from app.schemas.company import ShopCreate, ShopOut, ShopUpdate

router = APIRouter(tags=["shops"])


@router.get("/companies/{company_id}/shops", response_model=list[ShopOut])
async def list_shops(company_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Shop).where(Shop.company_id == company_id).order_by(Shop.id)
    )
    return result.scalars().all()


@router.post("/companies/{company_id}/shops", response_model=ShopOut, status_code=201)
async def create_shop(company_id: int, body: ShopCreate, db: AsyncSession = Depends(get_db)):
    company = await db.get(Company, company_id)
    if not company:
        raise HTTPException(404, "Company not found")
    shop = Shop(company_id=company_id, **body.model_dump())
    db.add(shop)
    await db.commit()
    await db.refresh(shop)
    return shop


@router.get("/shops/{shop_id}", response_model=ShopOut)
async def get_shop(shop_id: int, db: AsyncSession = Depends(get_db)):
    shop = await db.get(Shop, shop_id)
    if not shop:
        raise HTTPException(404, "Shop not found")
    return shop


@router.patch("/shops/{shop_id}", response_model=ShopOut)
async def update_shop(shop_id: int, body: ShopUpdate, db: AsyncSession = Depends(get_db)):
    shop = await db.get(Shop, shop_id)
    if not shop:
        raise HTTPException(404, "Shop not found")
    for field, value in body.model_dump(exclude_none=True).items():
        setattr(shop, field, value)
    await db.commit()
    await db.refresh(shop)
    return shop
