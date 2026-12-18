
from fastapi import APIRouter, Depends, HTTPException

from app.core.dependencies import get_current_api_key
from app.services.analytics_service import (
    get_analytics_overview,
    get_api_key_analytics,
)

router = APIRouter(
    prefix="/analytics",
    tags=["Analytics"],
)


@router.get("/overview")
async def analytics_overview(
    api_key: dict = Depends(get_current_api_key),
):
    return await get_analytics_overview()

@router.get("/keys/{key_id}")
async def api_key_analytics(
    key_id: str,
    api_key: dict = Depends(get_current_api_key),
):
    if key_id != str(api_key["_id"]):
        raise HTTPException(
            status_code=403,
            detail="You can only access your own API key analytics",
        )

    return await get_api_key_analytics(key_id)
