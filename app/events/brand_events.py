import uuid

from app.database.session import async_session_factory
from app.events.bus import EventBus
from app.services import matchmaking_service


async def handle_brand_onboarded(brand_id: str) -> None:
    async with async_session_factory() as db:
        await matchmaking_service.match_brand_to_recent_events(db, uuid.UUID(brand_id))


def register(bus: EventBus) -> None:
    bus.subscribe("brand.onboarded", handle_brand_onboarded)
