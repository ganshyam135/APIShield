
import json
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from bson import ObjectId

from app.main import app


class FakeAnalyticsRedis:
    def __init__(self):
        self.data = {
            "analytics:total_requests": "10",
            "analytics:total_latency_ms": "250",
            "analytics:status:200": "8",
            "analytics:status:401": "2",
        }

    async def get(self, key):
        return self.data.get(key)

    # async def keys(self, pattern):
    #     import fnmatch

    #     return [
    #         key for key in self.data
    #         if fnmatch.fnmatch(key, pattern)
    #     ]

    async def incr(self, key):
        self.data[key] = str(int(self.data.get(key, 0)) + 1)
        return int(self.data[key])

    async def incrbyfloat(self, key, amount):
        self.data[key] = str(
            float(self.data.get(key, 0)) + float(amount)
        )
        return float(self.data[key])

    async def scan_iter(self, match, count=100):
        import fnmatch

        for key in self.data:
            if fnmatch.fnmatch(key, match):
                yield key


class FakeAPIKeyCollection:
    def __init__(self):
        self.documents = {}

    async def find_one(self, query, projection=None):
        for document in self.documents.values():
            if document["api_key_hash"] == query.get("api_key_hash"):
                return dict(document)
        return None

    async def update_one(self, query, update):
        return SimpleNamespace(modified_count=1)


class AnalyticsTests(unittest.IsolatedAsyncioTestCase):

    async def asyncSetUp(self):
        self.collection = FakeAPIKeyCollection()

        self.collection_patch = patch(
            "app.repositories.api_key_repository.get_api_keys_collection",
            return_value=self.collection,
        )
        self.collection_patch.start()
        self.addCleanup(self.collection_patch.stop)

        self.redis = FakeAnalyticsRedis()

        self.redis_patch = patch(
            "app.services.analytics_service.get_redis",
            return_value=self.redis,
        )
        self.redis_patch.start()
        self.addCleanup(self.redis_patch.stop)

        from app.utils.security import hash_api_key

        self.api_key = "aps_live_test_analytics"
        self.key_id = ObjectId()

        key_prefix = f"analytics:key:{self.key_id}"
        self.redis.data.update(
            {
                f"{key_prefix}:total_requests": "10",
                f"{key_prefix}:total_latency_ms": "250",
                f"{key_prefix}:status:200": "8",
                f"{key_prefix}:status:401": "2",
            }
        )

        self.collection.documents[self.key_id] = {
            "_id": self.key_id,
            "name": "analytics-test",
            "api_key_hash": hash_api_key(self.api_key),
            "is_active": True,
        }

    async def request(self, path, api_key=None):
        headers = []

        if api_key:
            headers.append((b"x-api-key", api_key.encode()))

        scope = {
            "type": "http",
            "asgi": {"version": "3.0", "spec_version": "2.3"},
            "http_version": "1.1",
            "method": "GET",
            "scheme": "http",
            "path": path,
            "raw_path": path.encode(),
            "query_string": b"",
            "root_path": "",
            "headers": headers,
            "server": ("testserver", 80),
            "client": ("testclient", 123),
        }

        request_sent = False
        messages = []

        async def receive():
            nonlocal request_sent

            if request_sent:
                return {"type": "http.disconnect"}

            request_sent = True

            return {
                "type": "http.request",
                "body": b"",
                "more_body": False,
            }

        async def send(message):
            messages.append(message)

        await app(scope, receive, send)

        response_start = next(
            message for message in messages
            if message["type"] == "http.response.start"
        )

        response_body = b"".join(
            message.get("body", b"")
            for message in messages
            if message["type"] == "http.response.body"
        )

        return (
            response_start["status"],
            json.loads(response_body),
        )

    async def test_own_analytics_returns_200(self):
        status, response = await self.request(
            f"/analytics/keys/{self.key_id}",
            api_key=self.api_key,
        )

        self.assertEqual(status, 200)
        self.assertEqual(response["api_key_id"], str(self.key_id))
        self.assertEqual(response["total_requests"], 10)
        self.assertEqual(response["status_codes"]["200"], 8)
        self.assertEqual(response["average_latency_ms"], 25.0)

    async def test_other_key_analytics_returns_403(self):
        other_key_id = ObjectId()

        status, response = await self.request(
            f"/analytics/keys/{other_key_id}",
            api_key=self.api_key,
        )

        self.assertEqual(status, 403)
        self.assertEqual(
            response["detail"],
            "You can only access your own API key analytics",
        )

    async def test_missing_api_key_returns_401(self):
        status, response = await self.request(
            f"/analytics/keys/{self.key_id}"
        )

        self.assertEqual(status, 401)
        self.assertEqual(response["detail"], "Missing API key")

    async def test_global_analytics_returns_correct_values(self):
        status, response = await self.request(
            "/analytics/overview",
            api_key=self.api_key,
        )

        self.assertEqual(status, 200)
        self.assertEqual(response["total_requests"], 10)
        self.assertEqual(response["status_codes"]["200"], 8)
        self.assertEqual(response["status_codes"]["401"], 2)
        self.assertEqual(response["average_latency_ms"], 25.0)


if __name__ == "__main__":
    unittest.main()
