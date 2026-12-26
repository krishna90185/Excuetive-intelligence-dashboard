from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    database_url: str = "postgresql+psycopg://eid@localhost:5440/eid"
    redis_url: str = "redis://localhost:6379/0"
    gemini_api_key: str | None = None
    gemini_model: str | None = None
    jwt_secret: str | None = None
    seed_password: str | None = None
    cors_origins: str = "http://localhost:3000"


@lru_cache
def get_settings() -> Settings:
    return Settings()
