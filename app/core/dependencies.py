import uuid

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_token
from app.database.session import get_db
from app.models.brand_user import BrandUser
from app.models.enums import BrandUserRoleEnum

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


async def get_current_brand_user(
    token: str = Depends(oauth2_scheme), db: AsyncSession = Depends(get_db)
) -> BrandUser:
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = decode_token(token)
        user_id = uuid.UUID(payload["sub"])
    except (ValueError, KeyError) as exc:
        raise unauthorized from exc

    brand_user = await db.get(BrandUser, user_id)
    if brand_user is None:
        raise unauthorized

    return brand_user


def require_role(*roles: BrandUserRoleEnum):
    async def dependency(
        current_user: BrandUser = Depends(get_current_brand_user),
    ) -> BrandUser:
        if current_user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions"
            )
        return current_user

    return dependency
