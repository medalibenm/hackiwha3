from sqlalchemy import select

from app.models.platform_event import PlatformEvent
from tests.integration.test_opportunities_api import seed_opportunity
from tests.helpers import auth_headers, login_and_get_token, make_brand_with_owner


async def test_marking_seen_records_a_timestamp(db, client):
    from app.models.enums import OpportunityStatusEnum

    brand, _ = await make_brand_with_owner(db, "seen@example.com", "pw", {"name": "SeenBrand"})
    opportunity = await seed_opportunity(db, brand.id, "seen event", OpportunityStatusEnum.PENDING)
    token = await login_and_get_token(client, "seen@example.com", "pw")

    response = await client.post(
        f"/opportunities/{opportunity.id}/seen", headers=auth_headers(token)
    )

    assert response.status_code == 200
    row = (
        (
            await db.execute(
                select(PlatformEvent).where(PlatformEvent.opportunity_id == opportunity.id)
            )
        )
        .scalars()
        .one()
    )
    assert row.seen_at is not None


async def test_submitting_feedback_twice_updates_not_duplicates(db, client):
    from app.models.enums import OpportunityStatusEnum

    brand, _ = await make_brand_with_owner(
        db, "feedback@example.com", "pw", {"name": "FeedbackBrand"}
    )
    opportunity = await seed_opportunity(
        db, brand.id, "feedback event", OpportunityStatusEnum.PENDING
    )
    token = await login_and_get_token(client, "feedback@example.com", "pw")

    first = await client.post(
        f"/opportunities/{opportunity.id}/feedback",
        json={"feedback": "up"},
        headers=auth_headers(token),
    )
    second = await client.post(
        f"/opportunities/{opportunity.id}/feedback",
        json={"feedback": "down"},
        headers=auth_headers(token),
    )

    assert first.status_code == 200
    assert second.status_code == 200

    rows = (
        (
            await db.execute(
                select(PlatformEvent).where(PlatformEvent.opportunity_id == opportunity.id)
            )
        )
        .scalars()
        .all()
    )
    assert len(rows) == 1
    assert rows[0].feedback == "down"


async def test_feedback_is_queryable_per_brand(db, client):
    from app.models.enums import OpportunityStatusEnum

    brand, _ = await make_brand_with_owner(db, "query@example.com", "pw", {"name": "QueryBrand"})
    opportunity = await seed_opportunity(
        db, brand.id, "queryable event", OpportunityStatusEnum.PENDING
    )
    token = await login_and_get_token(client, "query@example.com", "pw")

    await client.post(
        f"/opportunities/{opportunity.id}/feedback",
        json={"feedback": "up"},
        headers=auth_headers(token),
    )

    row = (
        (
            await db.execute(
                select(PlatformEvent).where(
                    PlatformEvent.brand_id == brand.id,
                    PlatformEvent.opportunity_id == opportunity.id,
                )
            )
        )
        .scalars()
        .one()
    )
    assert row.feedback == "up"
