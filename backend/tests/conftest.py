"""Pytest runs against kitchen_sync_test, never the app's kitchen_sync database.

This module rewrites DATABASE_URL before any test imports app.db.session.
"""

from __future__ import annotations

import os
from urllib.parse import urlsplit, urlunsplit

import pytest


def _rewrite_database_name(url: str, database: str) -> str:
    parts = urlsplit(url)
    return urlunsplit(
        (parts.scheme, parts.netloc, f"/{database}", parts.query, parts.fragment)
    )


def _source_database_url() -> str:
    return os.environ.get(
        "DATABASE_URL",
        "postgresql+psycopg://kitchen:kitchen@db:5432/kitchen_sync",
    )


def _database_name(url: str) -> str:
    return urlsplit(url).path.lstrip("/").split("?")[0]


_SOURCE_DATABASE_URL = _source_database_url()

if "TEST_DATABASE_URL" in os.environ:
    os.environ["DATABASE_URL"] = os.environ["TEST_DATABASE_URL"]
elif not _database_name(_SOURCE_DATABASE_URL).endswith("_test"):
    os.environ["DATABASE_URL"] = _rewrite_database_name(
        _SOURCE_DATABASE_URL,
        "kitchen_sync_test",
    )

TEST_DATABASE_NAME = _database_name(os.environ["DATABASE_URL"])


def _ensure_test_database() -> None:
    from sqlalchemy import create_engine, text

    admin = create_engine(_SOURCE_DATABASE_URL, isolation_level="AUTOCOMMIT")
    try:
        with admin.connect() as connection:
            exists = connection.execute(
                text("SELECT 1 FROM pg_database WHERE datname = :name"),
                {"name": TEST_DATABASE_NAME},
            ).scalar()
            if not exists:
                connection.execute(text(f'CREATE DATABASE "{TEST_DATABASE_NAME}"'))
    finally:
        admin.dispose()


def _upgrade_test_database() -> None:
    from alembic import command
    from alembic.config import Config

    from app.core.config import get_settings

    get_settings.cache_clear()
    config = Config("alembic.ini")
    command.upgrade(config, "head")


def _seed_test_database() -> None:
    """TestClient does not always run API lifespan; seed users must exist to log in."""
    from app.core.config import get_settings
    from app.db.session import SessionLocal
    from app.services.auth import ensure_seed_users

    get_settings.cache_clear()
    db = SessionLocal()
    try:
        ensure_seed_users(db)
    finally:
        db.close()


def pytest_configure(config: pytest.Config) -> None:
    _ensure_test_database()
    _upgrade_test_database()
    _seed_test_database()


@pytest.fixture(autouse=True)
def _clear_settings_cache():
    from app.core.config import get_settings

    get_settings.cache_clear()
    yield
    get_settings.cache_clear()
