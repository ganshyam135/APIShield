
import time
import logging

from fastapi import Request
from app.services.analytics_service import record_request_metrics

logger = logging.getLogger(__name__)


async def rate_limit_headers_middleware(
    request: Request,
    call_next,
):
    start_time = time.perf_counter()

    response = await call_next(request)

    process_time = time.perf_counter() - start_time

    # Store request metrics for future analytics
    request.state.request_metrics = {
        "method": request.method,
        "path": request.url.path,
        "status_code": response.status_code,
        "duration_ms": round(process_time * 1000, 2),
        "api_key_id": getattr(request.state, "api_key_id", None),
    }

    try:
        await record_request_metrics(request.state.request_metrics)
    except Exception:
        logger.exception("Failed to record request analytics")

    # Preserve existing rate-limit headers
    rate_limit_headers = getattr(
        request.state,
        "rate_limit_headers",
        {},
    )

    for header, value in rate_limit_headers.items():
        response.headers[header] = value

    return response
