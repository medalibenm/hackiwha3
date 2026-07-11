from datetime import datetime

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.trend_signal import TrendSignal


async def create_if_not_exists(
    db: AsyncSession,
    *,
    source: str,
    external_id: str,
    title: str,
    url: str,
    published_at: datetime | None,
    raw_payload: dict,
) -> TrendSignal | None:
    """Insert a signal, deduplicating on (source, external_id). Returns None on duplicate."""
    stmt = (
        insert(TrendSignal)
        .values(
            source=source,
            external_id=external_id,
            title=title,
            url=url,
            published_at=published_at,
            raw_payload=raw_payload,
        )
        .on_conflict_do_nothing(index_elements=["source", "external_id"])
        .returning(TrendSignal.id)
    )
    new_id = (await db.execute(stmt)).scalar_one_or_none()
    if new_id is None:
        return None
    return await db.get(TrendSignal, new_id)
