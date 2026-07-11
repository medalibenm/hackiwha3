import asyncio
from datetime import datetime, timedelta, timezone

from app.core.celery_app import celery_app
from app.core.config import get_settings
from app.core.logging import get_logger
from app.database.session import async_session_factory
from app.repositories import event_repo

logger = get_logger(__name__)


@celery_app.task(name="app.services.event_retention_service.archive_stale_events")
def archive_stale_events() -> int:
    return asyncio.run(_archive_stale_events())


async def _archive_stale_events() -> int:
    """Archives verified events whose verified_at is older than
    EVENT_ARCHIVAL_DAYS. Archived events are excluded from both normal
    matchmaking (event_repo.find_similar) and backfill (get_verified_since)
    going forward, since both only consider non-archived/verified events."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=get_settings().event_archival_days)

    async with async_session_factory() as db:
        archived_count = await event_repo.archive_stale(db, cutoff)
        await db.commit()

    logger.info("retention.archived", count=archived_count, cutoff=cutoff.isoformat())
    return archived_count
