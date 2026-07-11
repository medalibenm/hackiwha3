import uuid
from datetime import datetime

from app.models.enums import RiskLevelEnum
from app.schemas.common import BaseSchema


class RiskAssessmentOut(BaseSchema):
    id: uuid.UUID
    opportunity_id: uuid.UUID
    risk_level: RiskLevelEnum
    risk_factors: list[str] | None
    recommendation: str
    created_at: datetime
