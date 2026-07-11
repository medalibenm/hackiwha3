from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.api_usage_log import APIUsageLog
from app.models.brand import Brand
from app.models.enums import APIProviderEnum, BrandStatusEnum
from app.models.event import Event
from app.models.opportunity import Opportunity
from app.schemas.stats import Stats

FALLBACK_ELIGIBLE_PROVIDERS = (APIProviderEnum.GROQ, APIProviderEnum.MISTRAL)
EMBED_ENDPOINT = "embed"


async def compute_platform_stats(db: AsyncSession) -> Stats:
    total_events = (await db.execute(select(func.count()).select_from(Event))).scalar_one()
    total_opportunities = (
        await db.execute(select(func.count()).select_from(Opportunity))
    ).scalar_one()
    active_brands = (
        await db.execute(
            select(func.count())
            .select_from(Brand)
            .where(Brand.status == BrandStatusEnum.ACTIVE)
        )
    ).scalar_one()

    return Stats(
        total_events=total_events,
        total_opportunities=total_opportunities,
        active_brands=active_brands,
    )


async def compute_cost_report(db: AsyncSession, window: timedelta) -> dict:
    since = datetime.now(timezone.utc) - window
    stmt = (
        select(
            APIUsageLog.provider,
            func.sum(APIUsageLog.calls),
            func.sum(APIUsageLog.tokens_in),
            func.sum(APIUsageLog.tokens_out),
            func.sum(APIUsageLog.cost_estimate),
        )
        .where(APIUsageLog.window_start >= since)
        .group_by(APIUsageLog.provider)
    )
    rows = (await db.execute(stmt)).all()

    return {
        provider.value: {
            "calls": int(calls or 0),
            "tokens_in": int(tokens_in or 0),
            "tokens_out": int(tokens_out or 0),
            "cost_estimate": float(cost_estimate or 0),
        }
        for provider, calls, tokens_in, tokens_out, cost_estimate in rows
    }


async def compute_fallback_rate(db: AsyncSession, window: timedelta) -> float:
    """% of reasoning-call attempts (Groq + Mistral, excluding embedding calls)
    that were served by Mistral — a high rate signals Groq capacity/rate-limit
    trouble worth investigating."""
    since = datetime.now(timezone.utc) - window
    stmt = (
        select(APIUsageLog.provider, func.sum(APIUsageLog.calls))
        .where(
            APIUsageLog.window_start >= since,
            APIUsageLog.provider.in_(FALLBACK_ELIGIBLE_PROVIDERS),
            APIUsageLog.endpoint != EMBED_ENDPOINT,
        )
        .group_by(APIUsageLog.provider)
    )
    counts = dict((await db.execute(stmt)).all())
    groq_calls = counts.get(APIProviderEnum.GROQ, 0) or 0
    mistral_calls = counts.get(APIProviderEnum.MISTRAL, 0) or 0
    total = groq_calls + mistral_calls

    if total == 0:
        return 0.0
    return (mistral_calls / total) * 100
