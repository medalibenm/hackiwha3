import asyncio
import uuid

from dateutil import parser as dateutil_parser

from app.core.ai_resilience import log_usage
from app.core.celery_app import celery_app
from app.core.config import get_settings
from app.core.currents_client import CurrentsAPIClient
from app.core.logging import get_logger
from app.database.session import async_session_factory
from app.events.bus import bus
from app.events.registry import register_all_subscribers
from app.models.enums import APIProviderEnum
from app.repositories import trend_signal_repo

logger = get_logger(__name__)
settings = get_settings()


@celery_app.task(name="app.services.ingestion_service.poll_currentsapi")
def poll_currentsapi() -> int:
    return asyncio.run(ingest_latest_news())


async def ingest_latest_news() -> int:
    """Poll CurrentsAPI, persist new signals (dedup on source+external_id),
    and publish 'signal.ingested' for each newly created one."""
    register_all_subscribers()
    client = CurrentsAPIClient()
    new_signal_ids: list[uuid.UUID] = []

    async with async_session_factory() as db:
        for category in settings.currents_categories_list:
            payload = await client.latest_news(category=category)
            await log_usage(provider=APIProviderEnum.CURRENTSAPI, endpoint="latest-news")

            for article in payload.get("news", []):
                if not all(article.get(key) for key in ("id", "title", "url")):
                    continue
                published_raw = article.get("published")
                published_at = dateutil_parser.parse(published_raw) if published_raw else None

                signal = await trend_signal_repo.create_if_not_exists(
                    db,
                    source="currentsapi",
                    external_id=str(article["id"]),
                    title=article["title"],
                    url=article["url"],
                    published_at=published_at,
                    raw_payload=article,
                )
                if signal is not None:
                    new_signal_ids.append(signal.id)

        await db.commit()

    logger.info("ingestion.poll_completed", new_signals=len(new_signal_ids))
    for signal_id in new_signal_ids:
        await bus.publish("signal.ingested", signal_id=str(signal_id))

    return len(new_signal_ids)
