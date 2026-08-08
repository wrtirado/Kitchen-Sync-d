from functools import lru_cache

from pydantic import Field, computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Environment-driven application settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Home Food Inventory API"
    app_version: str = "0.1.0"
    environment: str = "development"

    database_url: str = Field(
        default="postgresql+psycopg://kitchen:kitchen@localhost:5433/kitchen_sync",
        alias="DATABASE_URL",
    )
    db_pool_size: int = Field(default=5, alias="DB_POOL_SIZE")
    db_max_overflow: int = Field(default=10, alias="DB_MAX_OVERFLOW")

    # Comma-separated origins in env, e.g. "http://localhost:5174,http://127.0.0.1:5174"
    cors_origins_raw: str = Field(
        default="http://localhost:5174",
        alias="CORS_ORIGINS",
    )

    jwt_secret: str = Field(default="dev-change-me-jwt-secret", alias="JWT_SECRET")
    session_secret: str = Field(
        default="dev-change-me-session-secret",
        alias="SESSION_SECRET",
    )

    household_name: str = Field(default="Home", alias="HOUSEHOLD_NAME")
    seed_user_1_email: str = Field(default="alex@example.com", alias="SEED_USER_1_EMAIL")
    seed_user_1_password: str = Field(default="changeme", alias="SEED_USER_1_PASSWORD")
    seed_user_2_email: str = Field(default="sam@example.com", alias="SEED_USER_2_EMAIL")
    seed_user_2_password: str = Field(default="changeme", alias="SEED_USER_2_PASSWORD")

    @computed_field  # type: ignore[prop-decorator]
    @property
    def cors_origins(self) -> list[str]:
        return [
            origin.strip()
            for origin in self.cors_origins_raw.split(",")
            if origin.strip()
        ]


@lru_cache
def get_settings() -> Settings:
    return Settings()
