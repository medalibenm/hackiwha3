from app.models.enums import OpportunityStatusEnum
from app.repositories import event_repo, opportunity_repo
from tests.fakes import fake_embedding
from tests.helpers import auth_headers, login_and_get_token, make_brand_with_owner


async def seed_opportunity(db, brand_id, seed: str, status: OpportunityStatusEnum):
    embedding = fake_embedding(seed)
    event = await event_repo.create(
        db,
        {
            "title": seed,
            "summary": seed,
            "theme": seed,
            "theme_embedding": embedding,
            "ethical_alignment": seed,
            "ethical_alignment_embedding": embedding,
            "target_audience": seed,
            "target_audience_embedding": embedding,
            "industry": seed,
            "industry_embedding": embedding,
            "brand_voice": seed,
            "brand_voice_embedding": embedding,
        },
    )
    opportunity = await opportunity_repo.create(
        db,
        {
            "event_id": event.id,
            "brand_id": brand_id,
            "similarity_theme": 0.8,
            "similarity_ethical": 0.8,
            "similarity_audience": 0.8,
            "similarity_industry": 0.8,
            "similarity_voice": 0.8,
            "composite_score": 0.8,
            "relevance_score": 0.8,
            "confidence_score": 0.8,
            "match_reasoning": {"theme": "aligned"},
            "status": status,
        },
    )
    await db.commit()
    return opportunity


async def test_brand_only_sees_its_own_opportunities(db, client):
    brand_a, _ = await make_brand_with_owner(db, "a@example.com", "pw-a", {"name": "BrandA"})
    brand_b, _ = await make_brand_with_owner(db, "b@example.com", "pw-b", {"name": "BrandB"})

    await seed_opportunity(db, brand_a.id, "opportunity for A", OpportunityStatusEnum.PENDING)
    await seed_opportunity(db, brand_b.id, "opportunity for B", OpportunityStatusEnum.PENDING)

    token_a = await login_and_get_token(client, "a@example.com", "pw-a")
    response = await client.get("/opportunities", headers=auth_headers(token_a))

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert all(item["brand_id"] == str(brand_a.id) for item in body["items"])


async def test_requesting_another_brands_opportunity_is_forbidden(db, client):
    brand_a, _ = await make_brand_with_owner(db, "c@example.com", "pw-c", {"name": "BrandC"})
    brand_b, _ = await make_brand_with_owner(db, "d@example.com", "pw-d", {"name": "BrandD"})

    opportunity_b = await seed_opportunity(
        db, brand_b.id, "opportunity for D", OpportunityStatusEnum.PENDING
    )

    token_a = await login_and_get_token(client, "c@example.com", "pw-c")
    response = await client.get(
        f"/opportunities/{opportunity_b.id}", headers=auth_headers(token_a)
    )

    assert response.status_code == 403


async def test_filtering_by_status_returns_correct_subset(db, client):
    brand, _ = await make_brand_with_owner(db, "e@example.com", "pw-e", {"name": "BrandE"})

    await seed_opportunity(db, brand.id, "pending one", OpportunityStatusEnum.PENDING)
    await seed_opportunity(db, brand.id, "viewed one", OpportunityStatusEnum.VIEWED)
    await seed_opportunity(db, brand.id, "dismissed one", OpportunityStatusEnum.DISMISSED)

    token = await login_and_get_token(client, "e@example.com", "pw-e")
    response = await client.get(
        "/opportunities", params={"status": "VIEWED"}, headers=auth_headers(token)
    )

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["status"] == "VIEWED"
