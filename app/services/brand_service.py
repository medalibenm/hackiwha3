import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.ai_resilience import embed_text
from app.core.exceptions import BrandNotFoundException
from app.core.logging import get_logger
from app.events.bus import bus
from app.models.brand import Brand
from app.repositories import brand_repo
from app.schemas.brand import BrandCreate, BrandUpdate

logger = get_logger(__name__)

BRAND_AXES = ("brand_identity", "brand_values", "target_audience", "industry", "brand_voice")


async def onboard_brand(db: AsyncSession, data: BrandCreate) -> Brand:
    """Persist the brand's 5-axis profile, embed each axis individually,
    then publish 'brand.onboarded'."""
    brand = await brand_repo.create(db, data.model_dump())
    for axis in BRAND_AXES:
        setattr(brand, f"{axis}_embedding", await embed_text(getattr(brand, axis)))
    await db.commit()
    await db.refresh(brand)

    logger.info("brand.onboarded", brand_id=str(brand.id), name=brand.name)
    await bus.publish("brand.onboarded", brand_id=str(brand.id))
    return brand


async def update_brand(db: AsyncSession, brand_id: uuid.UUID, data: BrandUpdate) -> Brand:
    """Apply partial updates; re-embed only the axis fields that changed."""
    brand = await brand_repo.get(db, brand_id)
    if brand is None:
        raise BrandNotFoundException(f"Brand {brand_id} not found")

    changes = data.model_dump(exclude_unset=True, exclude_none=True)
    for field, value in changes.items():
        setattr(brand, field, value)
        if field in BRAND_AXES:
            setattr(brand, f"{field}_embedding", await embed_text(value))

    await db.commit()
    await db.refresh(brand)
    return brand
