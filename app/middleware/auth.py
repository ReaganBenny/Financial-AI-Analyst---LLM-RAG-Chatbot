"""Optional API-key authentication middleware for the Financial RAG Analyst.

When API_AUTH_KEY is set in the environment, all requests (except /health and /docs)
must include the header: `X-API-Key: <key>`.

If API_AUTH_KEY is not set, the middleware is a no-op (development mode).
"""
from __future__ import annotations

import os

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response

# Paths that are always public
PUBLIC_PATHS = {"/health", "/docs", "/openapi.json", "/redoc"}


class APIKeyMiddleware(BaseHTTPMiddleware):
    """Lightweight bearer-style middleware using X-API-Key header."""

    def __init__(self, app, api_key: str | None = None) -> None:  # noqa: ANN001
        super().__init__(app)
        self.api_key = api_key or os.getenv("API_AUTH_KEY")

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        # Skip auth if no key is configured (dev mode)
        if not self.api_key:
            return await call_next(request)

        # Skip auth for public endpoints
        if request.url.path in PUBLIC_PATHS:
            return await call_next(request)

        provided = request.headers.get("X-API-Key", "")
        if provided != self.api_key:
            return JSONResponse(
                status_code=401,
                content={"detail": "Invalid or missing API key. Provide X-API-Key header."},
            )

        return await call_next(request)
