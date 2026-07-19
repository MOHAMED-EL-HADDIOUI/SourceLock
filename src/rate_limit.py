"""Rate limiting middleware."""

import time
from collections import defaultdict

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from src.config import settings


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Per-IP rate limiting middleware."""

    def __init__(self, app):
        super().__init__(app)
        self._requests: dict[str, list[float]] = defaultdict(list)

    def _get_limit(self, path: str) -> int:
        if "/search" in path:
            return settings.rate_limit_search
        if "/ingest" in path:
            return settings.rate_limit_ingest
        if "/documents" in path:
            return settings.rate_limit_delete
        return 1000  # default: generous

    async def dispatch(self, request: Request, call_next):
        if request.url.path in ("/health", "/ready", "/live", "/metrics"):
            return await call_next(request)

        client_ip = request.client.host if request.client else "unknown"
        limit = self._get_limit(request.url.path)
        now = time.time()
        window = 60.0  # 1 minute

        key = f"{client_ip}:{request.url.path}"
        self._requests[key] = [t for t in self._requests[key] if now - t < window]

        if len(self._requests[key]) >= limit:
            return JSONResponse(
                status_code=429,
                content={
                    "error": {
                        "code": "RATE_LIMITED",
                        "message": f"Rate limit exceeded ({limit}/min)",
                        "retry_after": int(window - (now - self._requests[key][0])),
                    }
                },
                headers={"Retry-After": str(int(window - (now - self._requests[key][0])))},
            )

        self._requests[key].append(now)
        response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(limit)
        response.headers["X-RateLimit-Remaining"] = str(max(0, limit - len(self._requests[key])))
        return response
