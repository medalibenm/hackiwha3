import uuid

from app.database.session import async_session_factory
from app.events.bus import EventBus
from app.services import matchmaking_service


async def handle_event_verified(event_id: str) -> None:
    async with async_session_factory() as db:
        await matchmaking_service.match_event_to_brands(db, uuid.UUID(event_id))


def register(bus: EventBus) -> None:
    bus.subscribe("event.verified", handle_event_verified)
