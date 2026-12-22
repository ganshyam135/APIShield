
from app.db.redis import get_redis


async def record_request_metrics(metrics: dict) -> None:
    redis_client = get_redis()

    # Global analytics
    await redis_client.incr("analytics:total_requests")

    await redis_client.incr(
        f"analytics:status:{metrics['status_code']}"
    )

    await redis_client.incrbyfloat(
        "analytics:total_latency_ms",
        metrics["duration_ms"],
    )

    # Per-API-key analytics
    api_key_id = metrics.get("api_key_id")

    if api_key_id:
        prefix = f"analytics:key:{api_key_id}"

        await redis_client.incr(f"{prefix}:total_requests")

        await redis_client.incr(
            f"{prefix}:status:{metrics['status_code']}"
        )

        await redis_client.incrbyfloat(
            f"{prefix}:total_latency_ms",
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

    status_codes = {}

    async for key in redis_client.scan_iter(
        match="analytics:status:*",
        count=100,
    ):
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


async def get_api_key_analytics(api_key_id: str) -> dict:
    redis_client = get_redis()

    prefix = f"analytics:key:{api_key_id}"

    total_requests = int(
        await redis_client.get(f"{prefix}:total_requests") or 0
    )

    total_latency = float(
        await redis_client.get(f"{prefix}:total_latency_ms") or 0
    )

    status_codes = {}

    async for key in redis_client.scan_iter(
        match=f"{prefix}:status:*",
        count=100,
    ):
        status_code = key.split(":")[-1]
        count = int(await redis_client.get(key) or 0)
        status_codes[status_code] = count

    average_latency = (
        round(total_latency / total_requests, 2)
        if total_requests > 0
        else 0
    )

    return {
        "api_key_id": api_key_id,
        "total_requests": total_requests,
        "status_codes": status_codes,
        "average_latency_ms": average_latency,
    }