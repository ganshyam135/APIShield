from app.core.config import settings
from app.services.api_key_service import api_key_service
from app.utils.security import hash_api_key
from app.services.rate_limiter import check_rate_limit

from typing import Annotated

from fastapi import Depends, Header, HTTPException, status, Request
from fastapi.security import APIKeyHeader

def get_settings():
    return settings

api_key_header = APIKeyHeader(
    name="X-API-Key",
    scheme_name="ApiKeyAuth",
    auto_error=False,
)

async def get_api_key(
    api_key: Annotated[str | None, Depends(api_key_header)] = None,
) -> str:
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing API key",
        )

    return api_key

async def get_current_api_key(
    api_key: Annotated[str, Depends(get_api_key)],
) -> dict:
    api_key_hash = hash_api_key(api_key)

    document = await api_key_service.get_api_key_by_hash(api_key_hash)

    if document is None or not document["is_active"]:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or revoked API key",
        )

    await api_key_service.mark_api_key_used(str(document["_id"]))

    return document

async def enforce_rate_limit(
    request: Request,
    api_key: dict = Depends(get_current_api_key),
):
    allowed, remaining, reset = await check_rate_limit(
        api_key_id=str(api_key["_id"]),
        max_requests=settings.RATE_LIMIT_REQUESTS,
        window_seconds=settings.RATE_LIMIT_WINDOW,
    )

    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Try again later.",
            headers={
                "Retry-After": str(reset),
                "X-RateLimit-Limit": str(settings.RATE_LIMIT_REQUESTS),
                "X-RateLimit-Remaining": "0",
            },
        )
    
    request.state.api_key_id = str(api_key["_id"])

    request.state.rate_limit_headers = {
        "X-RateLimit-Limit": str(settings.RATE_LIMIT_REQUESTS),
        "X-RateLimit-Remaining": str(remaining),
        "X-RateLimit-Reset": str(reset),
    }

    return api_key