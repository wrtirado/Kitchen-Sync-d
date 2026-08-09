from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI

from app.db.session import SessionLocal, check_database_connection, engine
from app.services.auth import ensure_seed_users
from app.services.categories import list_categories
from app.services.locations import list_locations

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    logger.info("Starting application")
    if check_database_connection():
        logger.info("Database connectivity verified")
        db = SessionLocal()
        try:
            household = ensure_seed_users(db)
            category_count = len(
                list_categories(db, household.id, include_inactive=True)
            )
            location_count = len(
                list_locations(db, household.id, include_inactive=True)
            )
            logger.info(
                "Seed household ready: %s (%s categories, %s locations)",
                household.name,
                category_count,
                location_count,
            )
        except Exception:
            logger.exception("Failed to ensure seed users/catalog")
            db.rollback()
            raise
        finally:
            db.close()
    else:
        logger.error("Database connectivity check failed at startup")
    yield
    logger.info("Shutting down application")
    engine.dispose()
    logger.info("Database engine disposed")
