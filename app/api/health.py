from fastapi import APIRouter, Depends


from datetime import datetime, UTC

from app.core.config import Settings
from app.core.dependencies import get_settings
from app.db.redis import get_redis


router = APIRouter()


@router.get("/health")
async def health_check(
    settings: Settings = Depends(get_settings)
):
    return{
        "status": "healthy",
        "service": "APIShield",
        "version": "0.1.0",
        "timestamp": datetime.now(UTC).isoformat(),
    }

@router.get("/health/redis")
async def redis_health_check(
    redis_client=Depends(get_redis),
):
    await redis_client.set("apishield:health_check", "OK", ex=30)

    result = await redis_client.get("apishield:health_check")

    return {
        "redis": "healthy" if result == "OK" else "unhealthy",
        "test_value": result,
    }