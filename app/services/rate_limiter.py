
from app.db.redis import get_redis


RATE_LIMIT_SCRIPT = """
local current = redis.call("INCR", KEYS[1])

if current == 1 then
    redis.call("EXPIRE", KEYS[1], ARGV[1])
end

local ttl = redis.call("TTL", KEYS[1])

return {current, ttl}
"""


async def check_rate_limit(
    api_key_id: str,
    max_requests: int,
    window_seconds: int,
) -> tuple[bool, int, int]:
    redis_client = get_redis()

    redis_key = f"ratelimit:{api_key_id}"

    result = await redis_client.eval(
        RATE_LIMIT_SCRIPT,
        1,
        redis_key,
        window_seconds,
    )

    request_count = int(result[0])
    remaining_time = max(int(result[1]), 0)

    allowed = request_count <= max_requests
    remaining_requests = max(max_requests - request_count, 0)

    return allowed, remaining_requests, remaining_time
