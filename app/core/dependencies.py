from app.core.config import settings
from app.services.api_key_service import api_key_service
from app.utils.security import hash_api_key

from typing import Annotated

from fastapi import Depends, Header, HTTPException, status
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