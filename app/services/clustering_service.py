import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.ai_resilience import embed_text
from app.core.config import get_settings
from app.core.logging import get_logger
from app.events.bus import bus
from app.models.enums import EventStatusEnum
from app.models.event import Event
from app.models.trend_signal import TrendSignal
from app.repositories import event_repo

logger = get_logger(__name__)


async def cluster_signal(db: AsyncSession, signal_id: uuid.UUID) -> Event:
    """Attach a signal to a semantically similar existing event, or create a
    new raw event shell for it. Publishes 'event.updated' either way."""
    signal = await db.get(TrendSignal, signal_id)
    if signal is None:
        raise ValueError(f"TrendSignal {signal_id} not found")
    if signal.event_id is not None:
        event = await event_repo.get(db, signal.event_id)
        assert event is not None
        return event

    embedding = await embed_text(signal.title)
    threshold = get_settings().clustering_similarity_threshold

    event = await event_repo.find_similar(db, embedding, threshold)
    if event is not None:
        signal.event_id = event.id
        event.source_count += 1
        logger.info("clustering.merged", signal_id=str(signal_id), event_id=str(event.id))
    else:
        event = await event_repo.create(
            db,
            {
                "title": signal.title,
                "summary": "",
                "theme": signal.title,
                "theme_embedding": embedding,
                "ethical_alignment": "",
                "target_audience": "",
                "industry": "",
                "brand_voice": "",
                "status": EventStatusEnum.RAW,
                "source_count": 1,
            },
        )
        signal.event_id = event.id
        logger.info("clustering.new_event", signal_id=str(signal_id), event_id=str(event.id))

    await db.commit()
    await bus.publish("event.updated", event_id=str(event.id))
    return event
