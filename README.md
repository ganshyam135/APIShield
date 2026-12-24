# APIShield

**A backend-focused API key management, rate limiting, and observability platform built with FastAPI, MongoDB, and Redis.**

APIShield is a production-oriented backend project that provides API key generation and authentication, request rate limiting, and usage analytics. It uses Redis for fast request tracking and MongoDB for persistent API key storage, with Docker Compose for containerized deployment.

## Features

### API Key Management

- Generate secure API keys using Python's `secrets` module.
- Hash API keys using SHA-256 before storing them.
- Return the plaintext API key only when it is created.
- List and retrieve API key metadata.
- Revoke API keys without deleting their records.

### Authentication and Authorization

- Authenticate requests using the `X-API-Key` header.
- Validate API keys against their stored hashes.
- Reject missing, invalid, and revoked API keys.
- Restrict per-key analytics access to the authenticated API key owner.

### Rate Limiting

- Redis-backed request rate limiting.
- Atomic request counting using a Redis Lua script.
- Configurable request limits and time windows.
- HTTP 429 responses when the limit is exceeded.
- Rate-limit response headers, including `Retry-After`.

### Analytics and Observability

- Middleware-based request instrumentation.
- Track HTTP methods, paths, response status codes, and request latency.
- Global request analytics.
- Per-API-key usage analytics.
- Calculate average request latency.
- Use Redis `SCAN` for incremental key iteration instead of blocking `KEYS` operations.

### Testing and Deployment

- Automated tests using Pytest.
- Mocked dependencies for isolated testing.
- Load testing using Locust.
- Dockerized API, MongoDB, and Redis services.
- GitHub Actions CI workflow.

## Architecture

```mermaid
flowchart TD
    A[Client / Postman] --> B[FastAPI Application]
    B --> C[Authentication]
    C --> D[API Key Repository]
    D --> E[(MongoDB)]
    C --> F[Rate Limiter]
    F --> G[(Redis)]
    F --> H[Protected Endpoints]
    B --> I[Request Middleware]
    I --> J[Analytics Service]
    J --> G
```

### Request Flow

1. The client sends a request with an `X-API-Key` header.
2. FastAPI validates the API key against its SHA-256 hash stored in MongoDB.
3. The rate limiter checks the request count in Redis.
4. If allowed, the request proceeds to the protected endpoint.
5. Middleware records request metrics.
6. Analytics data is stored in Redis for global and per-key reporting.

## Tech Stack

| Technology        | Purpose                                  |
| ----------------- | ---------------------------------------- |
| Python            | Backend programming language             |
| FastAPI           | REST API framework                       |
| Pydantic Settings | Configuration management                 |
| MongoDB           | Persistent API key storage               |
| Motor             | Asynchronous MongoDB access              |
| Redis             | Rate limiting and analytics              |
| redis-py          | Asynchronous Redis client                |
| Docker            | Containerization                         |
| Docker Compose    | Multi-container orchestration            |
| Pytest            | Automated testing                        |
| Locust            | Load testing                             |
| uv                | Python dependency and project management |
| GitHub Actions    | Continuous integration                   |
| Postman           | API testing                              |

## Project Structure

```text
APIShield/
├── app/
│   ├── api/
│   │   ├── health.py
│   │   ├── api_keys.py
│   │   ├── protected.py
│   │   └── analytics.py
│   ├── core/
│   │   ├── config.py
│   │   ├── dependencies.py
│   │   ├── logging.py
│   │   └── middleware.py
│   ├── db/
│   │   ├── database.py
│   │   └── redis.py
│   ├── schemas/
│   │   └── api_key.py
│   ├── repositories/
│   │   └── api_key_repository.py
│   ├── services/
│   │   ├── api_key_service.py
│   │   ├── rate_limiter.py
│   │   └── analytics_service.py
│   └── main.py
├── tests/
├── postman/
│   └── APIShield.postman_collection.json
├── .github/
│   └── workflows/
│       └── ci.yml
├── Dockerfile
├── compose.yaml
├── locustfile.py
├── pyproject.toml
└── README.md
```

## Getting Started

### Prerequisites

- Docker Desktop with Docker Compose
- Git

### Run with Docker Compose

Clone the repository:

```bash
git clone https://github.com/ganshyam135/APIShield.git
cd APIShield
```

Build and start the services:

```bash
docker compose up --build -d
```

Check the running containers:

```bash
docker compose ps
```

View application logs:

```bash
docker compose logs -f api
```

The API will be available at:

```text
http://localhost:8000
```

Interactive API documentation:

```text
http://localhost:8000/docs
```

### Stop the services

```bash
docker compose stop
```

To remove containers and the Compose network:

```bash
docker compose down
```

The named MongoDB volume is preserved unless you explicitly remove it with `-v`.

## API Endpoints

| Method | Endpoint                    | Description                                      |
| ------ | --------------------------- | ------------------------------------------------ |
| GET    | `/health`                   | Application health check                         |
| GET    | `/health/redis`             | Redis connectivity check                         |
| POST   | `/api-keys`                 | Create an API key                                |
| GET    | `/api-keys`                 | List API keys                                    |
| GET    | `/api-keys/{key_id}`        | Retrieve API key details                         |
| PATCH  | `/api-keys/{key_id}/revoke` | Revoke an API key                                |
| GET    | `/protected/profile`        | Example authenticated and rate-limited endpoint  |
| GET    | `/analytics/overview`       | Retrieve global analytics                        |
| GET    | `/analytics/keys/{key_id}`  | Retrieve analytics for the authenticated API key |

Protected endpoints require the following header:

```http
X-API-Key: your_api_key
```

## Postman Collection

The repository includes a Postman collection for testing APIShield endpoints.

**Collection location:**

```text
postman/APIShield.postman_collection.json
```

### Import and Run

1. Open Postman.
2. Import the collection JSON from the `postman/` directory.
3. Create a local environment named `APIShield Local`.
4. Add the following variables:

| Variable     | Initial value           |
| ------------ | ----------------------- |
| `base_url`   | `http://localhost:8000` |
| `api_key`    | Leave blank             |
| `api_key_id` | Leave blank             |

5. Select the environment.
6. Run the `Create API Key` request to automatically populate the API key variables.
7. Execute the collection using Postman Runner.

The collection covers:

- API key creation.
- Valid, invalid, and missing API key authentication.
- Rate limiting.
- Global and per-key analytics.
- API key revocation and revoked-key verification.

Keep your actual Postman environment export private. Never commit active API keys.

## Automated Testing

Run the test suite locally:

```bash
uv run pytest -v
```

The implemented test suite currently contains **9 passing tests** covering authentication, rate limiting, and analytics behavior using mocked dependencies.

## Continuous Integration

APIShield uses GitHub Actions to run automated tests on pushes and pull requests targeting `main`.

The workflow:

1. Checks out the repository.
2. Installs `uv`.
3. Sets up Python.
4. Installs locked dependencies.
5. Executes the Pytest suite.

## Load Testing

Locust was used to evaluate API performance under different concurrent user loads.

### Benchmark Results

| Concurrent Users | Requests | Throughput | Average Latency | P95 Latency | Failures |
| ---------------: | -------: | ---------: | --------------: | ----------: | -------: |
|               10 |      576 |    4.7 RPS |        24.48 ms |       28 ms |        0 |
|               25 |    1,464 |   11.8 RPS |        22.15 ms |       33 ms |        0 |
|               50 |    2,879 |   24.5 RPS |        31.84 ms |       44 ms |        0 |

### Rate Limiting Validation

A separate test with 10 concurrent users confirmed that the configured limit of 5 requests per 60 seconds was enforced.

- Successful requests: 5
- Rate-limited responses: 286
- HTTP status for rejected requests: `429 Too Many Requests`

**Note:** These are local development environment benchmarks, not production capacity measurements. Results depend on hardware, configuration, and workload.

## Future Improvements

- Add API key expiration and rotation.
- Introduce more granular rate-limit policies.
- Add persistent historical analytics.
- Add structured dashboards for API usage.
- Improve observability with distributed tracing and metrics.
- Add integration tests using real MongoDB and Redis services.

## Author

**Ganshyam Suthar**

[GitHub](https://github.com/ganshyam135)  
[APIShield Repository](https://github.com/ganshyam135/APIShield)
