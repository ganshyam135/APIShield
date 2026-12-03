from fastapi import APIRouter, Depends

from app.core.dependencies import get_current_api_key

router = APIRouter(
    prefix="/protected",
    tags=["Protected"],
)


@router.get("/profile")
async def protected_profile(
    api_key: dict = Depends(get_current_api_key),
):
    return {
        "message": "You have successfully authenticated!",
        "api_key_name": api_key["name"],
    }