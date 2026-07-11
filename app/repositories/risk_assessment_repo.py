import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.risk_assessment import RiskAssessment


async def create(db: AsyncSession, opportunity_id: uuid.UUID, data: dict) -> RiskAssessment:
    assessment = RiskAssessment(opportunity_id=opportunity_id, **data)
    db.add(assessment)
    await db.flush()
    return assessment


async def get_by_opportunity(db: AsyncSession, opportunity_id: uuid.UUID) -> RiskAssessment | None:
    stmt = select(RiskAssessment).where(RiskAssessment.opportunity_id == opportunity_id)
    return (await db.execute(stmt)).scalar_one_or_none()
