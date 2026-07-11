import uuid

from app.database.session import async_session_factory
from app.events.bus import EventBus
from app.services import clustering_service


async def handle_signal_ingested(signal_id: str) -> None:
    async with async_session_factory() as db:
        await clustering_service.cluster_signal(db, uuid.UUID(signal_id))


def register(bus: EventBus) -> None:
    bus.subscribe("signal.ingested", handle_signal_ingested)
