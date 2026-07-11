import uuid
from datetime import datetime

from app.models.enums import EventStatusEnum, SentimentEnum, TrendStageEnum
from app.schemas.common import BaseSchema


class EventOut(BaseSchema):
    id: uuid.UUID
    title: str
    summary: str
    sentiment: SentimentEnum | None
    trend_stage: TrendStageEnum | None
    theme: str
    ethical_alignment: str
    target_audience: str
    industry: str
    brand_voice: str
    status: EventStatusEnum
    source_count: int
    detected_at: datetime
    verified_at: datetime | None
