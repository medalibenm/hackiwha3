from celery import Celery

from app.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "trendsync",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["app.services.ingestion_service", "app.services.event_retention_service"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    broker_connection_retry_on_startup=True,
)


@celery_app.task(name="trendsync.ping")
def ping() -> str:
    return "pong"


from app.core import beat_schedule  # noqa: E402,F401  (registers celery_app.conf.beat_schedule)
