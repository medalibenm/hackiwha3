import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_brand_user
from app.core.exceptions import BrandNotFoundException
from app.database.session import get_db
from app.models.brand_user import BrandUser
from app.repositories import brand_repo
from app.schemas.brand import BrandCreate, BrandOut, BrandUpdate
from app.services import brand_service

router = APIRouter(prefix="/brands", tags=["brands"])


@router.post("", response_model=BrandOut, status_code=status.HTTP_201_CREATED)
async def create_brand(data: BrandCreate, db: AsyncSession = Depends(get_db)) -> BrandOut:
    brand = await brand_service.onboard_brand(db, data)
    return brand


@router.get("/me", response_model=BrandOut)
async def get_my_brand(
    current_user: BrandUser = Depends(get_current_brand_user),
    db: AsyncSession = Depends(get_db),
) -> BrandOut:
    brand = await brand_repo.get(db, current_user.brand_id)
    if brand is None:
        raise BrandNotFoundException(f"Brand {current_user.brand_id} not found")
    return brand


@router.patch("/me", response_model=BrandOut)
async def update_my_brand(
    data: BrandUpdate,
    current_user: BrandUser = Depends(get_current_brand_user),
    db: AsyncSession = Depends(get_db),
) -> BrandOut:
    return await brand_service.update_brand(db, current_user.brand_id, data)


@router.patch("/{brand_id}", response_model=BrandOut)
async def update_brand(
    brand_id: uuid.UUID, data: BrandUpdate, db: AsyncSession = Depends(get_db)
) -> BrandOut:
    brand = await brand_service.update_brand(db, brand_id, data)
    return brand
