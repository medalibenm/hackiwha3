import pytest
from sqlalchemy import select

from app.models.brand import Brand
from app.services import brand_service
from tests.fakes import fake_embedding

BRAND_PAYLOAD = {
    "name": "VoltFit",
    "brand_identity": "consumer fitness technology brand for everyday athletes",
    "brand_values": "proactive wellness innovation and honest coaching",
    "target_audience": "health conscious adults aged twenty five to fifty",
    "industry": "fitness technology and connected wearables",
    "brand_voice": "energetic encouraging and upbeat",
}

AXES = ("brand_identity", "brand_values", "target_audience", "industry", "brand_voice")


@pytest.fixture
def embed_calls(monkeypatch):
    calls: list[str] = []

    async def tracking_embed(text: str) -> list[float]:
        calls.append(text)
        return fake_embedding(text)

    monkeypatch.setattr(brand_service, "embed_text", tracking_embed)
    return calls


async def test_onboarding_populates_all_embeddings_and_publishes(
    db, client, recorder, embed_calls
):
    recorder.listen("brand.onboarded")

    response = await client.post("/brands", json=BRAND_PAYLOAD)

    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "VoltFit"
    assert not any("embedding" in key for key in body)

    brand = (await db.execute(select(Brand))).scalar_one()
    for axis in AXES:
        assert getattr(brand, f"{axis}_embedding") is not None
    assert len(embed_calls) == 5
    assert recorder.events["brand.onboarded"] == [{"brand_id": str(brand.id)}]


async def test_onboarding_missing_axis_is_rejected(db, client, embed_calls):
    payload = {k: v for k, v in BRAND_PAYLOAD.items() if k != "brand_voice"}

    response = await client.post("/brands", json=payload)

    assert response.status_code == 422
    assert (await db.execute(select(Brand))).scalar_one_or_none() is None
    assert embed_calls == []


async def test_update_reembeds_only_the_changed_axis(db, client, embed_calls):
    create_response = await client.post("/brands", json=BRAND_PAYLOAD)
    brand_id = create_response.json()["id"]
    assert len(embed_calls) == 5

    brand = (await db.execute(select(Brand))).scalar_one()
    before = {axis: [float(x) for x in getattr(brand, f"{axis}_embedding")] for axis in AXES}
    db.expire_all()

    new_voice = "bold rebellious and provocative"
    patch_response = await client.patch(f"/brands/{brand_id}", json={"brand_voice": new_voice})

    assert patch_response.status_code == 200
    assert embed_calls[5:] == [new_voice]

    brand = (await db.execute(select(Brand))).scalar_one()
    after = {axis: [float(x) for x in getattr(brand, f"{axis}_embedding")] for axis in AXES}
    assert after["brand_voice"] != before["brand_voice"]
    for axis in AXES:
        if axis != "brand_voice":
            assert after[axis] == before[axis]
    assert brand.brand_voice == new_voice
