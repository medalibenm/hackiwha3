import uuid
from datetime import datetime

from app.models.enums import BrandStatusEnum
from app.schemas.common import BaseSchema


class BrandCreate(BaseSchema):
    name: str
    brand_identity: str
    brand_values: str
    target_audience: str
    industry: str
    brand_voice: str


class BrandUpdate(BaseSchema):
    name: str | None = None
    brand_identity: str | None = None
    brand_values: str | None = None
    target_audience: str | None = None
    industry: str | None = None
    brand_voice: str | None = None
    status: BrandStatusEnum | None = None


class BrandOut(BaseSchema):
    id: uuid.UUID
    name: str
    brand_identity: str
    brand_values: str
    target_audience: str
    industry: str
    brand_voice: str
    status: BrandStatusEnum
    created_at: datetime
    updated_at: datetime
