from datetime import timedelta

from app.models.api_usage_log import APIUsageLog
from app.models.enums import APIProviderEnum
from app.services import stats_service

WINDOW = timedelta(days=7)


async def test_stats_with_no_data_returns_zeros_without_errors(db):
    stats = await stats_service.compute_platform_stats(db)

    assert stats.total_events == 0
    assert stats.total_opportunities == 0
    assert stats.active_brands == 0

    cost_report = await stats_service.compute_cost_report(db, WINDOW)
    assert cost_report == {}

    fallback_rate = await stats_service.compute_fallback_rate(db, WINDOW)
    assert fallback_rate == 0.0


async def test_cost_report_sums_correctly_across_providers(db):
    db.add_all(
        [
            APIUsageLog(provider=APIProviderEnum.GROQ, endpoint="matchmaking", calls=1, tokens_in=100, tokens_out=50),
            APIUsageLog(provider=APIProviderEnum.GROQ, endpoint="risk_assessment", calls=1, tokens_in=200, tokens_out=80),
            APIUsageLog(provider=APIProviderEnum.MISTRAL, endpoint="embed", calls=1, tokens_in=10, tokens_out=None),
            APIUsageLog(provider=APIProviderEnum.CURRENTSAPI, endpoint="latest-news", calls=1),
        ]
    )
    await db.commit()

    report = await stats_service.compute_cost_report(db, WINDOW)

    assert report["GROQ"] == {"calls": 2, "tokens_in": 300, "tokens_out": 130, "cost_estimate": 0.0}
    assert report["MISTRAL"] == {"calls": 1, "tokens_in": 10, "tokens_out": 0, "cost_estimate": 0.0}
    assert report["CURRENTSAPI"] == {"calls": 1, "tokens_in": 0, "tokens_out": 0, "cost_estimate": 0.0}


async def test_fallback_rate_correct_against_seeded_data(db):
    db.add_all(
        [
            # 3 successful Groq calls (no fallback needed)
            APIUsageLog(provider=APIProviderEnum.GROQ, endpoint="event_intelligence", calls=1),
            APIUsageLog(provider=APIProviderEnum.GROQ, endpoint="matchmaking", calls=1),
            APIUsageLog(provider=APIProviderEnum.GROQ, endpoint="risk_assessment", calls=1),
            # 1 Groq failure + Mistral fallback (one logical call, two rows)
            APIUsageLog(provider=APIProviderEnum.GROQ, endpoint="creative_assistant", calls=1),
            APIUsageLog(provider=APIProviderEnum.MISTRAL, endpoint="creative_assistant", calls=1),
            # embedding calls must not count toward the reasoning fallback rate
            APIUsageLog(provider=APIProviderEnum.MISTRAL, endpoint="embed", calls=1),
            APIUsageLog(provider=APIProviderEnum.MISTRAL, endpoint="embed", calls=1),
        ]
    )
    await db.commit()

    rate = await stats_service.compute_fallback_rate(db, WINDOW)

    # 1 mistral row out of 5 total reasoning-call rows (4 groq + 1 mistral)
    assert rate == 20.0
