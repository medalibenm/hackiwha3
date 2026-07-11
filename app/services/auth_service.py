import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import EmailAlreadyRegisteredException, UnauthorizedException
from app.core.security import create_access_token, hash_password, verify_password
from app.models.brand_user import BrandUser
from app.models.enums import BrandUserRoleEnum
from app.repositories import brand_user_repo
from app.schemas.auth import TokenOut
from app.schemas.brand import BrandCreate
from app.services import brand_service


async def register_brand_owner(
    db: AsyncSession, brand_id: uuid.UUID, email: str, password: str
) -> BrandUser:
    brand_user = await brand_user_repo.create(
        db,
        {
            "brand_id": brand_id,
            "email": email,
            "password_hash": hash_password(password),
            "role": BrandUserRoleEnum.OWNER,
        },
    )
    await db.commit()
    return brand_user


async def register(
    db: AsyncSession, email: str, password: str, brand_data: BrandCreate
) -> TokenOut:
    """Signup: creates the Brand and its owner BrandUser together, then logs
    the owner straight in. Checked up front so a taken email never leaves an
    orphaned Brand (with its embeddings and backfill run) behind it."""
    if await brand_user_repo.get_by_email(db, email) is not None:
        raise EmailAlreadyRegisteredException(f"{email} is already registered")

    brand = await brand_service.onboard_brand(db, brand_data)
    brand_user = await register_brand_owner(db, brand.id, email, password)

    token = create_access_token({"sub": str(brand_user.id), "brand_id": str(brand.id)})
    return TokenOut(access_token=token)


async def login(db: AsyncSession, email: str, password: str) -> TokenOut:
    brand_user = await brand_user_repo.get_by_email(db, email)
    if brand_user is None or not verify_password(password, brand_user.password_hash):
        raise UnauthorizedException("Invalid email or password")

    token = create_access_token({"sub": str(brand_user.id), "brand_id": str(brand_user.brand_id)})
    return TokenOut(access_token=token)
