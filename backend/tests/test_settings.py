from app.core.config import Settings, get_settings


def test_settings_loads_database_url(monkeypatch) -> None:
    get_settings.cache_clear()
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql+psycopg://test:test@db:5432/testdb",
    )
    monkeypatch.setenv("CORS_ORIGINS", "http://localhost:5174,http://127.0.0.1:5174")

    settings = get_settings()

    assert settings.database_url.endswith("/testdb")
    assert settings.cors_origins == [
        "http://localhost:5174",
        "http://127.0.0.1:5174",
    ]
    get_settings.cache_clear()


def test_settings_defaults_are_present() -> None:
    settings = Settings(
        _env_file=None,
        DATABASE_URL="postgresql+psycopg://kitchen:kitchen@localhost:5433/kitchen_sync",
    )
    assert settings.app_name
    assert settings.jwt_secret
    assert settings.db_pool_size > 0
