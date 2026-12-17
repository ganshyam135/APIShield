
from app.db.redis import get_redis


async def record_request_metrics(metrics: dict) -> None:
    redis_client = get_redis()

    await redis_client.incr("analytics:total_requests")

    await redis_client.incr(
        f"analytics:status:{metrics['status_code']}"
    )

    await redis_client.incrbyfloat(
        "analytics:total_latency_ms",
        metrics["duration_ms"],
    )


async def get_analytics_overview() -> dict:
    redis_client = get_redis()

    total_requests = int(
        await redis_client.get("analytics:total_requests") or 0
    )

    total_latency = float(
        await redis_client.get("analytics:total_latency_ms") or 0
    )

    status_keys = await redis_client.keys("analytics:status:*")

    status_codes = {}

    for key in status_keys:
        status_code = key.split(":")[-1]
        count = int(await redis_client.get(key) or 0)
        status_codes[status_code] = count

    average_latency = (
        round(total_latency / total_requests, 2)
        if total_requests > 0
        else 0
    )

    return {
        "total_requests": total_requests,
        "status_codes": status_codes,
        "average_latency_ms": average_latency,
    }
