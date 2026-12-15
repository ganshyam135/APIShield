
from fastapi import APIRouter, Depends

from app.core.dependencies import get_current_api_key
from app.services.analytics_service import get_analytics_overview

router = APIRouter(
    prefix="/analytics",
    tags=["Analytics"],
)


@router.get("/overview")
async def analytics_overview(
    api_key: dict = Depends(get_current_api_key),
):
    return await get_analytics_overview()
