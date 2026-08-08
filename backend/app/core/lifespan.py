from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI

from app.db.session import check_database_connection, engine

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    logger.info("Starting application")
    if check_database_connection():
        logger.info("Database connectivity verified")
    else:
        logger.error("Database connectivity check failed at startup")
    yield
    logger.info("Shutting down application")
    engine.dispose()
    logger.info("Database engine disposed")
