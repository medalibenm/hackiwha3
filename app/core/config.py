from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    environment: str = "development"
    log_level: str = "INFO"
    cors_origins: str = "http://localhost:3000"

    database_url: str
    redis_url: str

    groq_api_key: str = ""
    mistral_api_key: str = ""
    currentsapi_key: str = ""

    jwt_secret: str
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440

    backfill_window_days: int = 7
    event_archival_days: int = 30

    currents_categories: str = "business,technology"
    clustering_similarity_threshold: float = 0.85
    matchmaking_composite_threshold: float = 0.5

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def currents_categories_list(self) -> list[str]:
        return [c.strip() for c in self.currents_categories.split(",") if c.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
