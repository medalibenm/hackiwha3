from celery.schedules import crontab

from app.core.celery_app import celery_app

celery_app.conf.beat_schedule = {
    "poll-currentsapi-every-3h": {
        "task": "app.services.ingestion_service.poll_currentsapi",
        "schedule": crontab(minute=0, hour="*/3"),
    },
    "archive-stale-events-daily": {
        "task": "app.services.event_retention_service.archive_stale_events",
        "schedule": crontab(minute=0, hour=0),
    },
}
