from sqlalchemy import select

from app.core.security import decode_token
from app.models.brand import Brand
from app.models.brand_user import BrandUser
from app.services import brand_service
from tests.fakes import fake_embed_text
from tests.helpers import DEFAULT_BRAND, make_brand_with_owner


async def test_valid_login_returns_usable_jwt(db, client):
    brand, brand_user = await make_brand_with_owner(db, "owner@voltfit.example", "correct-horse")

    response = await client.post(
        "/auth/login", json={"email": "owner@voltfit.example", "password": "correct-horse"}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    payload = decode_token(body["access_token"])
    assert payload["sub"] == str(brand_user.id)
    assert payload["brand_id"] == str(brand.id)


async def test_wrong_password_returns_401(db, client):
    await make_brand_with_owner(db, "owner2@voltfit.example", "correct-horse")

    response = await client.post(
        "/auth/login", json={"email": "owner2@voltfit.example", "password": "wrong-password"}
    )

    assert response.status_code == 401


async def test_token_scopes_requests_to_the_right_brand(db, client):
    brand, _ = await make_brand_with_owner(db, "owner3@voltfit.example", "correct-horse")
    login_response = await client.post(
        "/auth/login", json={"email": "owner3@voltfit.example", "password": "correct-horse"}
    )
    token = login_response.json()["access_token"]

    response = await client.get(
        "/opportunities", headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert response.json()["total"] == 0


async def test_register_creates_brand_and_owner_and_returns_usable_token(db, client, monkeypatch):
    monkeypatch.setattr(brand_service, "embed_text", fake_embed_text)

    response = await client.post(
        "/auth/register",
        json={"email": "new-owner@example.com", "password": "correct-horse", "brand": DEFAULT_BRAND},
    )

    assert response.status_code == 201
    body = response.json()
    payload = decode_token(body["access_token"])

    brand = (await db.execute(select(Brand).where(Brand.name == DEFAULT_BRAND["name"]))).scalar_one()
    brand_user = (
        await db.execute(select(BrandUser).where(BrandUser.email == "new-owner@example.com"))
    ).scalar_one()
    assert payload["sub"] == str(brand_user.id)
    assert payload["brand_id"] == str(brand.id)
    assert brand_user.role.value == "OWNER"

    # The returned token must work for a normal authenticated request.
    me_check = await client.get(
        "/opportunities", headers={"Authorization": f"Bearer {body['access_token']}"}
    )
    assert me_check.status_code == 200

    # And logging in again afterward with the same credentials must work.
    login_response = await client.post(
        "/auth/login", json={"email": "new-owner@example.com", "password": "correct-horse"}
    )
    assert login_response.status_code == 200


async def test_register_duplicate_email_is_rejected_without_orphaning_a_brand(
    db, client, monkeypatch
):
    monkeypatch.setattr(brand_service, "embed_text", fake_embed_text)

    first = await client.post(
        "/auth/register",
        json={"email": "dup@example.com", "password": "pw", "brand": DEFAULT_BRAND},
    )
    assert first.status_code == 201
    brands_after_first = (await db.execute(select(Brand))).scalars().all()

    second = await client.post(
        "/auth/register",
        json={
            "email": "dup@example.com",
            "password": "different-pw",
            "brand": {**DEFAULT_BRAND, "name": "SomeOtherBrand"},
        },
    )

    assert second.status_code == 409
    brands_after_second = (await db.execute(select(Brand))).scalars().all()
    assert len(brands_after_second) == len(brands_after_first)


async def test_register_missing_brand_axis_returns_422_and_creates_nothing(db, client, monkeypatch):
    monkeypatch.setattr(brand_service, "embed_text", fake_embed_text)
    incomplete_brand = {k: v for k, v in DEFAULT_BRAND.items() if k != "brand_voice"}

    response = await client.post(
        "/auth/register",
        json={"email": "incomplete@example.com", "password": "pw", "brand": incomplete_brand},
    )

    assert response.status_code == 422
    assert (await db.execute(select(Brand))).scalar_one_or_none() is None
    assert (await db.execute(select(BrandUser))).scalar_one_or_none() is None
