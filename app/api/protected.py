from fastapi import APIRouter, Depends

from app.core.dependencies import enforce_rate_limit

router = APIRouter(
    prefix="/protected",
    tags=["Protected"],
)


@router.get("/profile")
async def protected_profile(
    api_key: dict = Depends(enforce_rate_limit),
):
    return {
        "message": "You have successfully authenticated!",
        "api_key_name": api_key["name"],
    }