import uuid

from app.database.session import async_session_factory
from app.events.bus import EventBus
from app.services import creative_service, risk_service


async def handle_opportunity_created_risk(opportunity_id: str) -> None:
    async with async_session_factory() as db:
        await risk_service.assess(db, uuid.UUID(opportunity_id))


async def handle_opportunity_created_creative(opportunity_id: str) -> None:
    async with async_session_factory() as db:
        await creative_service.generate(db, uuid.UUID(opportunity_id))


def register(bus: EventBus) -> None:
    # Two independent subscribers on the same event — EventBus.publish fans
    # them out concurrently via asyncio.gather, so neither blocks the other.
    bus.subscribe("opportunity.created", handle_opportunity_created_risk)
    bus.subscribe("opportunity.created", handle_opportunity_created_creative)
