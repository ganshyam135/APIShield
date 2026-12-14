
from fastapi import Request


async def rate_limit_headers_middleware(
    request: Request,
    call_next,
):
    response = await call_next(request)

    rate_limit_headers = getattr(
        request.state,
        "rate_limit_headers",
        {},
    )

    for header, value in rate_limit_headers.items():
        response.headers[header] = value

    return response
