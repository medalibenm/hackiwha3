import uuid
from datetime import datetime

from pydantic import EmailStr

from app.models.enums import BrandUserRoleEnum
from app.schemas.common import BaseSchema


class BrandUserCreate(BaseSchema):
    email: EmailStr
    password: str


class BrandUserOut(BaseSchema):
    id: uuid.UUID
    brand_id: uuid.UUID
    email: EmailStr
    role: BrandUserRoleEnum
    created_at: datetime
