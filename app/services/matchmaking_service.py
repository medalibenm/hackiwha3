import math
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.exceptions import BrandNotFoundException, EventNotFoundException
from app.core.logging import get_logger
from app.events.bus import bus
from app.models.brand import Brand
from app.models.event import Event
from app.models.opportunity import Opportunity
from app.repositories import brand_repo, event_repo, opportunity_repo
from app.services.agents.matchmaking import run_matchmaking

logger = get_logger(__name__)

# (event embedding attr, brand embedding attr, event text attr, brand text attr,
#  shared axis label, Opportunity similarity column)
AXIS_PAIRS = (
    ("theme_embedding", "brand_identity_embedding", "theme", "brand_identity", "theme", "similarity_theme"),
    (
        "ethical_alignment_embedding",
        "brand_values_embedding",
        "ethical_alignment",
        "brand_values",
        "ethical_alignment",
        "similarity_ethical",
    ),
    (
        "target_audience_embedding",
        "target_audience_embedding",
        "target_audience",
        "target_audience",
        "target_audience",
        "similarity_audience",
    ),
    ("industry_embedding", "industry_embedding", "industry", "industry", "industry", "similarity_industry"),
    (
        "brand_voice_embedding",
        "brand_voice_embedding",
        "brand_voice",
        "brand_voice",
        "brand_voice",
        "similarity_voice",
    ),
)
AXIS_WEIGHT = 0.2


def cosine_similarity(a, b) -> float:
    dot = sum(float(x) * float(y) for x, y in zip(a, b))
    norm_a = math.sqrt(sum(float(x) * float(x) for x in a))
    norm_b = math.sqrt(sum(float(y) * float(y) for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def compute_axis_similarities(event: Event, brand: Brand) -> dict[str, float]:
    """Returns {axis_label: cosine_similarity} for each of the 5 axis pairs."""
    return {
        label: cosine_similarity(getattr(event, event_embed_attr), getattr(brand, brand_embed_attr))
        for event_embed_attr, brand_embed_attr, _et, _bt, label, _col in AXIS_PAIRS
    }


def weighted_composite(similarities: dict[str, float]) -> float:
    return sum(similarities.values()) * AXIS_WEIGHT


def _similarity_columns(similarities: dict[str, float]) -> dict[str, float]:
    return {column: similarities[label] for *_rest, label, column in AXIS_PAIRS}


def _event_axes(event: Event) -> dict[str, str]:
    return {label: getattr(event, event_text_attr) for _ee, _be, event_text_attr, _bta, label, _c in AXIS_PAIRS}


def _brand_axes(brand: Brand) -> dict[str, str]:
    return {label: getattr(brand, brand_text_attr) for _ee, _be, _eta, brand_text_attr, label, _c in AXIS_PAIRS}


async def _create_opportunity_for(
    db: AsyncSession, event: Event, brand: Brand, similarities: dict[str, float], composite: float
) -> Opportunity:
    agent_output = await run_matchmaking(_event_axes(event), _brand_axes(brand), similarities)

    return await opportunity_repo.create(
        db,
        {
            "event_id": event.id,
            "brand_id": brand.id,
            **_similarity_columns(similarities),
            "composite_score": composite,
            "relevance_score": agent_output.relevance_score,
            "confidence_score": agent_output.confidence_score,
            "match_reasoning": agent_output.match_reasoning,
        },
    )


async def _try_create_opportunity(
    db: AsyncSession, event: Event, brand: Brand, similarities: dict[str, float], composite: float
) -> Opportunity | None:
    """Creates and commits a single opportunity immediately, isolated from the
    rest of the batch. If the reasoning agent fails for this one candidate
    (e.g. both Groq and Mistral exhausted), rolls back just this attempt,
    logs it, and returns None — instead of a single failure silently
    discarding every opportunity already committed earlier in the same run,
    or aborting the remaining candidates in the batch."""
    try:
        opportunity = await _create_opportunity_for(db, event, brand, similarities, composite)
        await db.commit()
        return opportunity
    except Exception:
        await db.rollback()
        logger.exception(
            "matchmaking.candidate_failed", event_id=str(event.id), brand_id=str(brand.id)
        )
        return None


async def match_event_to_brands(db: AsyncSession, event_id: uuid.UUID) -> list[Opportunity]:
    """For every active brand, score the event against it on 5 axes; create an
    Opportunity (and publish 'opportunity.created') only for brands whose
    composite score clears the threshold and that don't already have one."""
    event = await event_repo.get(db, event_id)
    if event is None:
        raise EventNotFoundException(f"Event {event_id} not found")

    threshold = get_settings().matchmaking_composite_threshold
    brands = await brand_repo.get_all_active(db)
    created: list[Opportunity] = []

    for brand in brands:
        if await opportunity_repo.exists(db, event.id, brand.id):
            continue

        similarities = compute_axis_similarities(event, brand)
        composite = weighted_composite(similarities)
        if composite < threshold:
            continue

        opportunity = await _try_create_opportunity(db, event, brand, similarities, composite)
        if opportunity is not None:
            created.append(opportunity)

    logger.info("matchmaking.completed", event_id=str(event.id), opportunities_created=len(created))
    for opportunity in created:
        await bus.publish("opportunity.created", opportunity_id=str(opportunity.id))

    return created


async def match_brand_to_recent_events(
    db: AsyncSession, brand_id: uuid.UUID, window_days: int | None = None
) -> list[Opportunity]:
    """The reverse of match_event_to_brands: for a newly onboarded brand,
    scores it against recently verified events so the brand gets a populated
    feed immediately instead of waiting for the next news cycle. Reuses the
    exact same scoring/threshold/dedup logic and publishes 'opportunity.created'
    per row, so risk and creative are produced by the normal subscribers —
    no special-cased backfill path."""
    brand = await brand_repo.get(db, brand_id)
    if brand is None:
        raise BrandNotFoundException(f"Brand {brand_id} not found")

    window = window_days if window_days is not None else get_settings().backfill_window_days
    since = datetime.now(timezone.utc) - timedelta(days=window)
    threshold = get_settings().matchmaking_composite_threshold

    events = await event_repo.get_verified_since(db, since)
    created: list[Opportunity] = []

    for event in events:
        if await opportunity_repo.exists(db, event.id, brand.id):
            continue

        similarities = compute_axis_similarities(event, brand)
        composite = weighted_composite(similarities)
        if composite < threshold:
            continue

        opportunity = await _try_create_opportunity(db, event, brand, similarities, composite)
        if opportunity is not None:
            created.append(opportunity)

    logger.info("backfill.completed", brand_id=str(brand.id), opportunities_created=len(created))
    for opportunity in created:
        await bus.publish("opportunity.created", opportunity_id=str(opportunity.id))

    return created
