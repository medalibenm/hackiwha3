import pytest
from sqlalchemy import select

from app.core.config import get_settings
from app.models.event import Event
from app.repositories import trend_signal_repo
from app.services import clustering_service
from tests.fakes import fake_embed_text

TITLE_NEAR_DUP_1 = "bitcoin surges past 100k as global investors celebrate wildly"
TITLE_NEAR_DUP_2 = "bitcoin surges past 100k as global investors celebrate loudly"
TITLE_UNRELATED = "local bakery wins regional croissant championship award today"


@pytest.fixture(autouse=True)
def _fake_embeddings(monkeypatch):
    monkeypatch.setattr(clustering_service, "embed_text", fake_embed_text)


async def make_signal(db, title: str, external_id: str):
    signal = await trend_signal_repo.create_if_not_exists(
        db,
        source="currentsapi",
        external_id=external_id,
        title=title,
        url=f"https://example.com/{external_id}",
        published_at=None,
        raw_payload={"title": title},
    )
    await db.commit()
    return signal


async def test_near_duplicates_cluster_into_one_event(db, recorder):
    recorder.listen("event.updated")
    s1 = await make_signal(db, TITLE_NEAR_DUP_1, "dup-1")
    s2 = await make_signal(db, TITLE_NEAR_DUP_2, "dup-2")

    e1 = await clustering_service.cluster_signal(db, s1.id)
    e2 = await clustering_service.cluster_signal(db, s2.id)

    assert e1.id == e2.id
    events = (await db.execute(select(Event))).scalars().all()
    assert len(events) == 1
    assert events[0].source_count == 2
    assert len(recorder.events["event.updated"]) == 2
    assert all(p["event_id"] == str(e1.id) for p in recorder.events["event.updated"])


async def test_unrelated_article_creates_new_event(db):
    s1 = await make_signal(db, TITLE_NEAR_DUP_1, "u-1")
    s2 = await make_signal(db, TITLE_UNRELATED, "u-2")

    e1 = await clustering_service.cluster_signal(db, s1.id)
    e2 = await clustering_service.cluster_signal(db, s2.id)

    assert e1.id != e2.id
    events = (await db.execute(select(Event))).scalars().all()
    assert len(events) == 2
    assert all(e.source_count == 1 for e in events)


async def test_threshold_is_configurable_via_settings(db, monkeypatch):
    # With an extreme threshold, even near-duplicates refuse to merge —
    # proving the threshold is read from settings, not hardcoded.
    monkeypatch.setattr(get_settings(), "clustering_similarity_threshold", 0.999)

    s1 = await make_signal(db, TITLE_NEAR_DUP_1, "t-1")
    s2 = await make_signal(db, TITLE_NEAR_DUP_2, "t-2")

    e1 = await clustering_service.cluster_signal(db, s1.id)
    e2 = await clustering_service.cluster_signal(db, s2.id)

    assert e1.id != e2.id
    events = (await db.execute(select(Event))).scalars().all()
    assert len(events) == 2
