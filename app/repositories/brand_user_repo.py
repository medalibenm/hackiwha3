from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.brand_user import BrandUser


async def create(db: AsyncSession, data: dict) -> BrandUser:
    brand_user = BrandUser(**data)
    db.add(brand_user)
    await db.flush()
    return brand_user


async def get_by_email(db: AsyncSession, email: str) -> BrandUser | None:
    stmt = select(BrandUser).where(BrandUser.email == email)
    return (await db.execute(stmt)).scalar_one_or_none()
