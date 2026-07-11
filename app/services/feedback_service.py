import uuid
from datetime import datetime, timezone
from typing import Literal

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ForbiddenException, OpportunityNotFoundException
from app.models.platform_event import PlatformEvent
from app.repositories import opportunity_repo, platform_event_repo


async def _verify_ownership(db: AsyncSession, opportunity_id: uuid.UUID, brand_id: uuid.UUID) -> None:
    opportunity = await opportunity_repo.get(db, opportunity_id)
    if opportunity is None:
        raise OpportunityNotFoundException(f"Opportunity {opportunity_id} not found")
    if opportunity.brand_id != brand_id:
        raise ForbiddenException("This opportunity belongs to another brand")


async def mark_seen(db: AsyncSession, opportunity_id: uuid.UUID, brand_id: uuid.UUID) -> PlatformEvent:
    await _verify_ownership(db, opportunity_id, brand_id)
    platform_event = await platform_event_repo.create_or_update(
        db, opportunity_id, brand_id, seen_at=datetime.now(timezone.utc)
    )
    await db.commit()
    return platform_event


async def submit_feedback(
    db: AsyncSession, opportunity_id: uuid.UUID, brand_id: uuid.UUID, feedback: Literal["up", "down"]
) -> PlatformEvent:
    await _verify_ownership(db, opportunity_id, brand_id)
    platform_event = await platform_event_repo.create_or_update(
        db, opportunity_id, brand_id, feedback=feedback
    )
    await db.commit()
    return platform_event
