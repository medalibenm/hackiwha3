import uuid
from datetime import datetime

from sqlalchemy import select, text, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.enums import EventStatusEnum
from app.models.event import Event


async def create(db: AsyncSession, data: dict) -> Event:
    event = Event(**data)
    db.add(event)
    await db.flush()
    return event


async def get(db: AsyncSession, event_id: uuid.UUID) -> Event | None:
    stmt = (
        select(Event)
        .options(selectinload(Event.trend_signals))
        .where(Event.id == event_id)
    )
    return (await db.execute(stmt)).scalar_one_or_none()


async def find_similar(
    db: AsyncSession, embedding: list[float], threshold: float
) -> Event | None:
    """Nearest non-archived event by cosine similarity on theme_embedding,
    or None if nothing clears the threshold."""
    # The ivfflat index is approximate; with few rows (or an index built before
    # data existed) the default probes=1 misses matches entirely. Scan all
    # lists so clustering recall is exact. SET LOCAL is transaction-scoped.
    await db.execute(text("SET LOCAL ivfflat.probes = 100"))
    distance = Event.theme_embedding.cosine_distance(embedding)
    stmt = (
        select(Event, distance.label("distance"))
        .where(Event.status != EventStatusEnum.ARCHIVED)
        .where(Event.theme_embedding.is_not(None))
        .order_by(distance)
        .limit(1)
    )
    row = (await db.execute(stmt)).first()
    if row is None:
        return None
    similarity = 1.0 - row.distance
    if similarity < threshold:
        return None
    return row.Event


async def get_verified_since(db: AsyncSession, since: datetime) -> list[Event]:
    stmt = select(Event).where(
        Event.status == EventStatusEnum.VERIFIED, Event.verified_at >= since
    )
    return list((await db.execute(stmt)).scalars().all())


async def archive_stale(db: AsyncSession, cutoff: datetime) -> int:
    """Archives verified events last touched before `cutoff`. Returns the
    number of rows archived."""
    stmt = (
        update(Event)
        .where(Event.status == EventStatusEnum.VERIFIED, Event.verified_at < cutoff)
        .values(status=EventStatusEnum.ARCHIVED)
    )
    result = await db.execute(stmt)
    return result.rowcount
