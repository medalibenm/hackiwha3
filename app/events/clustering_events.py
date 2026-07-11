import uuid

from app.database.session import async_session_factory
from app.events.bus import EventBus
from app.services import event_intelligence_service


async def handle_event_updated(event_id: str) -> None:
    async with async_session_factory() as db:
        await event_intelligence_service.verify_and_enrich(db, uuid.UUID(event_id))


def register(bus: EventBus) -> None:
    bus.subscribe("event.updated", handle_event_updated)
