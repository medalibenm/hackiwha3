import uuid
from datetime import datetime

from app.models.enums import OpportunityStatusEnum
from app.schemas.campaign_recommendation import CampaignRecommendationOut
from app.schemas.common import BaseSchema, PaginatedResponse
from app.schemas.event import EventOut
from app.schemas.risk_assessment import RiskAssessmentOut


class OpportunityOut(BaseSchema):
    id: uuid.UUID
    event_id: uuid.UUID
    brand_id: uuid.UUID
    similarity_theme: float
    similarity_ethical: float
    similarity_audience: float
    similarity_industry: float
    similarity_voice: float
    composite_score: float
    relevance_score: float
    confidence_score: float
    match_reasoning: dict
    status: OpportunityStatusEnum
    created_at: datetime
    event: EventOut | None = None


class OpportunityDetailOut(OpportunityOut):
    risk_assessment: RiskAssessmentOut | None = None
    campaign_recommendation: CampaignRecommendationOut | None = None


class OpportunityStatusUpdateRequest(BaseSchema):
    status: OpportunityStatusEnum


OpportunityListOut = PaginatedResponse[OpportunityOut]
