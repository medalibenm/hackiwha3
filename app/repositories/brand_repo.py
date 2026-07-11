import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.brand import Brand
from app.models.enums import BrandStatusEnum


async def create(db: AsyncSession, data: dict) -> Brand:
    brand = Brand(**data)
    db.add(brand)
    await db.flush()
    return brand


async def get(db: AsyncSession, brand_id: uuid.UUID) -> Brand | None:
    return await db.get(Brand, brand_id)


async def update(db: AsyncSession, brand_id: uuid.UUID, data: dict) -> Brand | None:
    brand = await db.get(Brand, brand_id)
    if brand is None:
        return None
    for field, value in data.items():
        setattr(brand, field, value)
    await db.flush()
    return brand


async def get_all_active(db: AsyncSession) -> list[Brand]:
    stmt = select(Brand).where(Brand.status == BrandStatusEnum.ACTIVE)
    return list((await db.execute(stmt)).scalars().all())
