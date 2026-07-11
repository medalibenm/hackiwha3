import asyncio

import httpx

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)

BASE_URL = "https://api.currentsapi.services/v1"


class CurrentsAPIClient:
    def __init__(self, api_key: str | None = None, max_retries: int = 3) -> None:
        settings = get_settings()
        self.api_key = api_key or settings.currentsapi_key
        self.max_retries = max_retries

    async def _get(self, path: str, params: dict) -> dict:
        request_params = {**params, "apiKey": self.api_key}
        url = f"{BASE_URL}{path}"
        backoff_seconds = 1.0

        async with httpx.AsyncClient(timeout=10) as client:
            for attempt in range(1, self.max_retries + 1):
                response = await client.get(url, params=request_params)

                if response.status_code == 429 and attempt < self.max_retries:
                    logger.warning(
                        "currentsapi.rate_limited", attempt=attempt, retry_in=backoff_seconds
                    )
                    await asyncio.sleep(backoff_seconds)
                    backoff_seconds *= 2
                    continue

                response.raise_for_status()
                return response.json()

        raise RuntimeError("CurrentsAPI request exhausted retries")

    async def latest_news(self, language: str = "en", category: str | None = None) -> dict:
        params: dict = {"language": language}
        if category:
            params["category"] = category
        return await self._get("/latest-news", params)

    async def search(self, keywords: str, language: str = "en") -> dict:
        return await self._get("/search", {"keywords": keywords, "language": language})
