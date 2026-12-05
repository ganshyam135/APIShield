import redis.asyncio as redis

from app.core.config import settings

redis_client: redis.Redis | None = None


async def connect_to_redis() -> None:
    global redis_client

    redis_client = redis.from_url(
        settings.redis_url,
        decode_responses=True,
    )

    await redis_client.ping()


async def close_redis_connection() -> None:
    if redis_client is not None:
        await redis_client.aclose()


def get_redis() -> redis.Redis:
    if redis_client is None:
        raise RuntimeError("Redis connection has not been initialized")

    return redis_client