from datetime import datetime, timedelta, timezone

from app.core.config import get_settings
from app.models.enums import EventStatusEnum
from app.repositories import event_repo
from app.services.event_retention_service import _archive_stale_events
from tests.fakes import fake_embedding

SEED_TEXT = "sustainable outdoor hiking gear for eco conscious adventurers"


async def make_verified_event(db, seed_text: str, verified_at, status=EventStatusEnum.VERIFIED):
    embedding = fake_embedding(seed_text)
    return await event_repo.create(
        db,
        {
            "title": seed_text,
            "summary": seed_text,
            "theme": seed_text,
            "theme_embedding": embedding,
            "ethical_alignment": seed_text,
            "ethical_alignment_embedding": embedding,
            "target_audience": seed_text,
            "target_audience_embedding": embedding,
            "industry": seed_text,
            "industry_embedding": embedding,
            "brand_voice": seed_text,
            "brand_voice_embedding": embedding,
            "status": status,
            "verified_at": verified_at,
        },
    )


async def test_events_older_than_archival_window_get_archived(db):
    archival_days = get_settings().event_archival_days
    now = datetime.now(timezone.utc)
    stale_event = await make_verified_event(db, SEED_TEXT, now - timedelta(days=archival_days + 5))
    await db.commit()

    archived_count = await _archive_stale_events()

    assert archived_count == 1
    await db.refresh(stale_event)
    assert stale_event.status == EventStatusEnum.ARCHIVED


async def test_recently_verified_events_are_untouched(db):
    now = datetime.now(timezone.utc)
    fresh_event = await make_verified_event(db, SEED_TEXT, now - timedelta(days=1))
    await db.commit()

    archived_count = await _archive_stale_events()

    assert archived_count == 0
    await db.refresh(fresh_event)
    assert fresh_event.status == EventStatusEnum.VERIFIED


async def test_archived_events_excluded_from_active_matching_pool(db):
    now = datetime.now(timezone.utc)
    await make_verified_event(
        db, SEED_TEXT, now - timedelta(days=1), status=EventStatusEnum.ARCHIVED
    )
    await db.commit()

    match = await event_repo.find_similar(db, fake_embedding(SEED_TEXT), threshold=0.5)

    assert match is None
