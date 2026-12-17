import json
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from bson import ObjectId

from app.core.config import settings
from app.main import app
from app.utils.security import hash_api_key


class FakeRedis:
    def __init__(self):
        self.counts = {}

    async def eval(self, script, key_count, redis_key, window_seconds):
        count = self.counts.get(redis_key, 0) + 1
        self.counts[redis_key] = count
        return [count, window_seconds]


class FakeAPIKeyCollection:
    def __init__(self):
        self.documents = {}

    async def insert_one(self, document):
        key_id = ObjectId()
        self.documents[key_id] = {**document, "_id": key_id}
        return SimpleNamespace(inserted_id=key_id)

    async def find_one(self, query, projection=None):
        if "_id" in query:
            document = self.documents.get(query["_id"])
            return dict(document) if document is not None else None

        for document in self.documents.values():
            if document["api_key_hash"] == query.get("api_key_hash"):
                return dict(document)

        return None

    async def update_one(self, query, update):
        document = self.documents.get(query["_id"])
        if document is None:
            return SimpleNamespace(modified_count=0)

        for field, value in update["$set"].items():
            document[field] = value
        return SimpleNamespace(modified_count=1)


class ProtectedAuthTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.collection = FakeAPIKeyCollection()
        self.collection_patch = patch(
            "app.repositories.api_key_repository.get_api_keys_collection",
            return_value=self.collection,
        )
        self.collection_patch.start()
        self.addCleanup(self.collection_patch.stop)

    async def request(self, path, method="GET", api_key=None, body=None):
        body_bytes = json.dumps(body).encode() if body is not None else b""
        headers = []
        if api_key is not None:
            headers.append((b"x-api-key", api_key.encode()))
        if body is not None:
            headers.append((b"content-type", b"application/json"))
            headers.append((b"content-length", str(len(body_bytes)).encode()))

        scope = {
            "type": "http",
            "asgi": {"version": "3.0", "spec_version": "2.3"},
            "http_version": "1.1",
            "method": method,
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
                "body": body_bytes,
                "more_body": False,
            }

        async def send(message):
            messages.append(message)

        await app(scope, receive, send)
        response_start = next(
            message for message in messages if message["type"] == "http.response.start"
        )
        response_body = b"".join(
            message.get("body", b"")
            for message in messages
            if message["type"] == "http.response.body"
        )
        return (
            response_start["status"],
            dict(response_start["headers"]),
            json.loads(response_body),
        )

    async def create_key(self):
        status_code, _, response = await self.request(
            "/api-keys",
            method="POST",
            body={"name": "integration-test"},
        )
        self.assertEqual(status_code, 201)
        return response["api_key"]

    async def test_valid_key_authenticates_and_reaches_rate_limiter(self):
        api_key = await self.create_key()
        limiter = AsyncMock(return_value=(True, 4, 60))

        with patch("app.core.dependencies.check_rate_limit", limiter):
            status_code, headers, response = await self.request(
                "/protected/profile",
                api_key=api_key,
            )

        self.assertEqual(status_code, 200)
        self.assertEqual(response["api_key_name"], "integration-test")
        limiter.assert_awaited_once()
        limited_key_id = limiter.await_args.kwargs["api_key_id"]
        stored = next(iter(self.collection.documents.values()))
        self.assertEqual(stored["api_key_hash"], hash_api_key(api_key))
        self.assertNotIn("api_key", stored)
        self.assertEqual(limited_key_id, str(stored["_id"]))
        self.assertEqual(limiter.await_args.kwargs["max_requests"], settings.RATE_LIMIT_REQUESTS)
        self.assertEqual(limiter.await_args.kwargs["window_seconds"], settings.RATE_LIMIT_WINDOW)
        self.assertEqual(headers[b"x-ratelimit-limit"], str(settings.RATE_LIMIT_REQUESTS).encode())
        self.assertEqual(headers[b"x-ratelimit-remaining"], b"4")
        self.assertEqual(headers[b"x-ratelimit-reset"], b"60")


    async def test_missing_key_is_rejected_before_rate_limiter(self):
        limiter = AsyncMock(return_value=(True, 4, 60))

        with patch("app.core.dependencies.check_rate_limit", limiter):
            status_code, _, response = await self.request(
                "/protected/profile"
            )

        self.assertEqual(status_code, 401)
        self.assertEqual(response["detail"], "Missing API key")
        limiter.assert_not_awaited()


    async def test_invalid_key_is_rejected_before_rate_limiter(self):
        limiter = AsyncMock(return_value=(True, 4, 60))

        with patch("app.core.dependencies.check_rate_limit", limiter):
            status_code, _, response = await self.request(
                "/protected/profile",
                api_key="aps_live_not-a-valid-key",
            )

        self.assertEqual(status_code, 401)
        self.assertEqual(response["detail"], "Invalid or revoked API key")
        limiter.assert_not_awaited()

    async def test_revoked_key_is_rejected_before_rate_limiter(self):
        api_key = await self.create_key()
        next(iter(self.collection.documents.values()))["is_active"] = False
        limiter = AsyncMock(return_value=(True, 4, 60))

        with patch("app.core.dependencies.check_rate_limit", limiter):
            status_code, _, response = await self.request(
                "/protected/profile",
                api_key=api_key,
            )

        self.assertEqual(status_code, 401)
        self.assertEqual(response["detail"], "Invalid or revoked API key")
        limiter.assert_not_awaited()

    async def test_rate_limit_exceeded_returns_429(self):
        api_key = await self.create_key()
        redis = FakeRedis()

        with patch("app.services.rate_limiter.get_redis", return_value=redis):
            for _ in range(settings.RATE_LIMIT_REQUESTS):
                status_code, _, _ = await self.request(
                    "/protected/profile",
                    api_key=api_key,
                )
                self.assertEqual(status_code, 200)

            status_code, headers, response = await self.request(
                "/protected/profile",
                api_key=api_key,
            )

        self.assertEqual(status_code, 429)
        self.assertEqual(response["detail"], "Rate limit exceeded. Try again later.")
        self.assertEqual(headers[b"retry-after"], str(settings.RATE_LIMIT_WINDOW).encode())
        self.assertEqual(headers[b"x-ratelimit-remaining"], b"0")
        self.assertEqual(sum(redis.counts.values()), settings.RATE_LIMIT_REQUESTS + 1)


if __name__ == "__main__":
    unittest.main()
