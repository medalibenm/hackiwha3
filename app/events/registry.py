import importlib

from app.core.logging import get_logger
from app.events.bus import bus

logger = get_logger(__name__)

# Extended incrementally as each feature adds its events/<name>.py subscriber module.
# Each listed module must expose a module-level `register(bus: EventBus) -> None`.
SUBSCRIBER_MODULES: list[str] = [
    "app.events.ingestion_events",  # signal.ingested -> clustering
    "app.events.clustering_events",  # event.updated -> enrichment
    "app.events.enrichment_events",  # event.verified -> matchmaking
    "app.events.matchmaking_events",  # opportunity.created -> risk (+ creative, added in Feature 7)
    "app.events.brand_events",  # brand.onboarded -> backfill matchmaking
]

_registered = False


def register_all_subscribers() -> None:
    global _registered
    if _registered:
        return

    for module_path in SUBSCRIBER_MODULES:
        module = importlib.import_module(module_path)
        module.register(bus)

    _registered = True
    logger.info("events.subscribers_registered", modules=list(SUBSCRIBER_MODULES))
