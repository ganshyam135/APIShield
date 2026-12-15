from contextlib import asynccontextmanager

from fastapi import FastAPI

from motor.motor_asyncio import AsyncIOMotorClient

from app.api.health import router as health_router
from app.core.config import settings
from app.db import database
from app.core.logging import logger
from app.api.api_keys import router as api_key_router
from app.api.protected import router as protected_router
from app.db.redis import connect_to_redis, close_redis_connection
from app.core.middleware import rate_limit_headers_middleware
from app.api.analytics import router as analytics_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Connecting to MongoDB...")

    database.client = AsyncIOMotorClient(settings.mongodb_url)
    database.database = database.client[settings.database_name]

    logger.info("MongoDB Connected!")

    logger.info("Connecting to Redis...")
    await connect_to_redis()
    logger.info("Redis Connected!")

    yield   

    logger.info("Closing MongoDB connection...")

    await close_redis_connection()
    logger.info("Redis Closed")

    database.client.close()

    logger.info("MongoDB Closed")


app = FastAPI(
    title=settings.app_name,
    description="Backend-focused API management and observability platform.",
    version=settings.app_version,
    lifespan=lifespan
)

app.middleware("http")(rate_limit_headers_middleware)

app.include_router(health_router)
app.include_router(api_key_router)
app.include_router(protected_router)
app.include_router(analytics_router)



