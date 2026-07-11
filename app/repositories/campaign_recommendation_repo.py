import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.campaign_recommendation import CampaignRecommendation


async def create(db: AsyncSession, opportunity_id: uuid.UUID, data: dict) -> CampaignRecommendation:
    recommendation = CampaignRecommendation(opportunity_id=opportunity_id, **data)
    db.add(recommendation)
    await db.flush()
    return recommendation


async def get_by_opportunity(
    db: AsyncSession, opportunity_id: uuid.UUID
) -> CampaignRecommendation | None:
    stmt = select(CampaignRecommendation).where(
        CampaignRecommendation.opportunity_id == opportunity_id
    )
    return (await db.execute(stmt)).scalar_one_or_none()
