import uuid

from sqlalchemy import exists as sa_exists
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.enums import OpportunityStatusEnum
from app.models.opportunity import Opportunity


async def create(db: AsyncSession, data: dict) -> Opportunity:
    opportunity = Opportunity(**data)
    db.add(opportunity)
    await db.flush()
    return opportunity


async def get(db: AsyncSession, opportunity_id: uuid.UUID) -> Opportunity | None:
    return await db.get(Opportunity, opportunity_id)


async def exists(db: AsyncSession, event_id: uuid.UUID, brand_id: uuid.UUID) -> bool:
    stmt = select(
        sa_exists().where(Opportunity.event_id == event_id, Opportunity.brand_id == brand_id)
    )
    return bool((await db.execute(stmt)).scalar())


async def get_with_event_and_brand(
    db: AsyncSession, opportunity_id: uuid.UUID
) -> Opportunity | None:
    stmt = (
        select(Opportunity)
        .options(selectinload(Opportunity.event), selectinload(Opportunity.brand))
        .where(Opportunity.id == opportunity_id)
    )
    return (await db.execute(stmt)).scalar_one_or_none()


async def get_with_risk_and_campaign(
    db: AsyncSession, opportunity_id: uuid.UUID
) -> Opportunity | None:
    stmt = (
        select(Opportunity)
        .options(
            selectinload(Opportunity.event),
            selectinload(Opportunity.risk_assessment),
            selectinload(Opportunity.campaign_recommendation),
        )
        .where(Opportunity.id == opportunity_id)
    )
    return (await db.execute(stmt)).scalar_one_or_none()


def _filtered(brand_id: uuid.UUID, status_filter: OpportunityStatusEnum | None):
    stmt = select(Opportunity).where(Opportunity.brand_id == brand_id)
    if status_filter is not None:
        stmt = stmt.where(Opportunity.status == status_filter)
    return stmt


async def get_for_brand(
    db: AsyncSession,
    brand_id: uuid.UUID,
    status_filter: OpportunityStatusEnum | None,
    skip: int,
    limit: int,
) -> list[Opportunity]:
    stmt = (
        _filtered(brand_id, status_filter)
        .options(selectinload(Opportunity.event))
        .order_by(Opportunity.created_at.desc())
        .offset(skip)
        .limit(limit)
    )
    return list((await db.execute(stmt)).scalars().all())


async def count_for_brand(
    db: AsyncSession, brand_id: uuid.UUID, status_filter: OpportunityStatusEnum | None
) -> int:
    stmt = select(func.count()).select_from(_filtered(brand_id, status_filter).subquery())
    return (await db.execute(stmt)).scalar_one()
