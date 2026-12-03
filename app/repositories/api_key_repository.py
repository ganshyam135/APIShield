from app.db.database import get_api_keys_collection

from bson import ObjectId
from datetime import datetime, timezone


class APIKeyRepository:

    async def create(self, document: dict):
        collection = get_api_keys_collection()

        result = await collection.insert_one(document)

        return result

    async def list_all(
    self,
    skip: int = 0,
    limit: int = 10,
) -> list[dict]:
        collection = get_api_keys_collection()

        cursor = (
            collection.find({}, {"api_key_hash": 0})
            .sort("created_at", -1)
            .skip(skip)
            .limit(limit)
        )

        return await cursor.to_list(length=limit)

    async def get_by_id(self, key_id: str) -> dict | None:
        if not ObjectId.is_valid(key_id):
            return None

        collection = get_api_keys_collection()

        return await collection.find_one(
            {"_id": ObjectId(key_id)},
            {"api_key_hash": 0},
        )

    async def revoke(self, key_id: str) -> bool:
        if not ObjectId.is_valid(key_id):
            return False

        collection = get_api_keys_collection()

        result = await collection.update_one(
            {
                "_id": ObjectId(key_id),
                "is_active": True,
            },
            {
                "$set": {
                    "is_active": False,
                }
            },
        )

        return result.modified_count == 1

    async def get_by_hash(self, api_key_hash: str) -> dict | None:
        collection = get_api_keys_collection()

        return await collection.find_one({
            "api_key_hash": api_key_hash
        })

    async def update_last_used(self, key_id: str) -> None:
        collection = get_api_keys_collection()

        await collection.update_one(
            {"_id": ObjectId(key_id)},
            {"$set": {"last_used_at": datetime.now(timezone.utc)}},
        )


api_key_repository = APIKeyRepository()