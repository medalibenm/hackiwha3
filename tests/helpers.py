from app.repositories import brand_repo
from app.services import auth_service
from tests.fakes import fake_embedding

DEFAULT_BRAND = {
    "name": "VoltFit",
    "brand_identity": "consumer fitness technology brand for everyday athletes",
    "brand_values": "proactive wellness innovation and honest coaching",
    "target_audience": "health conscious adults aged twenty five to fifty",
    "industry": "fitness technology and connected wearables",
    "brand_voice": "energetic encouraging and upbeat",
}


AXES = ("brand_identity", "brand_values", "target_audience", "industry", "brand_voice")


async def make_brand_with_owner(db, email: str, password: str, brand_data: dict | None = None):
    data = {**DEFAULT_BRAND, **(brand_data or {})}
    brand = await brand_repo.create(
        db,
        {
            **data,
            **{f"{axis}_embedding": fake_embedding(data[axis]) for axis in AXES},
        },
    )
    await db.commit()
    brand_user = await auth_service.register_brand_owner(db, brand.id, email, password)
    return brand, brand_user


async def login_and_get_token(client, email: str, password: str) -> str:
    response = await client.post("/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}
