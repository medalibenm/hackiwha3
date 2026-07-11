import uuid
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.platform_event import PlatformEvent


async def create_or_update(
    db: AsyncSession,
    opportunity_id: uuid.UUID,
    brand_id: uuid.UUID,
    seen_at: datetime | None = None,
    feedback: str | None = None,
) -> PlatformEvent:
    stmt = select(PlatformEvent).where(
        PlatformEvent.opportunity_id == opportunity_id, PlatformEvent.brand_id == brand_id
    )
    platform_event = (await db.execute(stmt)).scalar_one_or_none()

    if platform_event is None:
        platform_event = PlatformEvent(opportunity_id=opportunity_id, brand_id=brand_id)
        db.add(platform_event)

    if seen_at is not None:
        platform_event.seen_at = seen_at
    if feedback is not None:
        platform_event.feedback = feedback

    await db.flush()
    return platform_event
