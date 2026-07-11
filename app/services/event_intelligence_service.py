import uuid
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.ai_resilience import embed_text
from app.core.exceptions import AIEngineException, EventNotFoundException
from app.core.logging import get_logger
from app.events.bus import bus
from app.models.enums import EventStatusEnum
from app.models.event import Event
from app.repositories import event_repo
from app.services.agents.event_intelligence import (
    EventIntelligenceOutput,
    run_event_intelligence,
)

logger = get_logger(__name__)

EVENT_AXES = ("theme", "ethical_alignment", "target_audience", "industry", "brand_voice")


def _combine_signals(event: Event) -> str:
    parts = []
    for signal in event.trend_signals:
        description = (signal.raw_payload or {}).get("description", "")
        parts.append(f"Title: {signal.title}\n{description}".strip())
    return "\n\n".join(parts)


async def verify_and_enrich(db: AsyncSession, event_id: uuid.UUID) -> Event:
    """Run the Event Intelligence Agent over an event's attached signals and
    populate summary/sentiment/trend_stage plus all 5 axes and their embeddings.
    Idempotent: already-verified (or archived) events are returned untouched."""
    event = await event_repo.get(db, event_id)
    if event is None:
        raise EventNotFoundException(f"Event {event_id} not found")
    if event.status != EventStatusEnum.RAW:
        logger.info("enrichment.skipped", event_id=str(event_id), status=event.status)
        return event

    output = await run_event_intelligence(_combine_signals(event))
    if not isinstance(output, EventIntelligenceOutput):
        raise AIEngineException(
            "Event intelligence agent returned unstructured output; event stays raw"
        )

    event.summary = output.summary
    event.sentiment = output.sentiment
    event.trend_stage = output.trend_stage
    for axis in EVENT_AXES:
        value = getattr(output, axis)
        setattr(event, axis, value)
        setattr(event, f"{axis}_embedding", await embed_text(value))

    event.status = EventStatusEnum.VERIFIED
    event.verified_at = datetime.now(timezone.utc)
    await db.commit()

    logger.info("enrichment.verified", event_id=str(event.id))
    await bus.publish("event.verified", event_id=str(event.id))
    return event
