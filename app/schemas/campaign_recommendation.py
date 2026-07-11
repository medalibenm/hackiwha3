import uuid
from datetime import datetime

from app.schemas.common import BaseSchema


class CampaignRecommendationOut(BaseSchema):
    id: uuid.UUID
    opportunity_id: uuid.UUID
    concepts: list[str] | None
    content_ideas: list[str] | None
    ad_angles: list[str] | None
    cta: str | None
    created_at: datetime
