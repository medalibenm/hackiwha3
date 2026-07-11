import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ForbiddenException, OpportunityNotFoundException
from app.models.enums import OpportunityStatusEnum
from app.models.opportunity import Opportunity
from app.repositories import opportunity_repo


async def list_opportunities(
    db: AsyncSession,
    brand_id: uuid.UUID,
    status_filter: OpportunityStatusEnum | None,
    skip: int,
    limit: int,
) -> tuple[list[Opportunity], int]:
    items = await opportunity_repo.get_for_brand(db, brand_id, status_filter, skip, limit)
    total = await opportunity_repo.count_for_brand(db, brand_id, status_filter)
    return items, total


async def get_opportunity_detail(
    db: AsyncSession, opportunity_id: uuid.UUID, brand_id: uuid.UUID
) -> Opportunity:
    opportunity = await opportunity_repo.get_with_risk_and_campaign(db, opportunity_id)
    if opportunity is None:
        raise OpportunityNotFoundException(f"Opportunity {opportunity_id} not found")
    if opportunity.brand_id != brand_id:
        raise ForbiddenException("This opportunity belongs to another brand")
    return opportunity


async def update_status(
    db: AsyncSession,
    opportunity_id: uuid.UUID,
    brand_id: uuid.UUID,
    status: OpportunityStatusEnum,
) -> Opportunity:
    opportunity = await opportunity_repo.get(db, opportunity_id)
    if opportunity is None:
        raise OpportunityNotFoundException(f"Opportunity {opportunity_id} not found")
    if opportunity.brand_id != brand_id:
        raise ForbiddenException("This opportunity belongs to another brand")
    opportunity.status = status
    await db.commit()
    return await opportunity_repo.get_with_risk_and_campaign(db, opportunity_id)
