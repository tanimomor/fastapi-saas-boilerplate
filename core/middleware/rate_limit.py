"""At most N requests per minute from one client (IP), counted in Redis so all
workers share the count. If Redis is down, requests are let through."""

import logging
import time

from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

from core.config import settings
from core.redis import get_redis

log = logging.getLogger(__name__)

EXEMPT_PATHS = ("/health",)


class RateLimitMiddleware:
    def __init__(self, app: ASGIApp, per_minute: int | None = None) -> None:
        self.app = app
        self.per_minute = per_minute or settings.rate_limit_per_minute

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["path"].startswith(EXEMPT_PATHS):
            await self.app(scope, receive, send)
            return
        headers = dict(scope.get("headers") or [])
        # Behind Nginx the real client is in X-Real-IP.
        client = headers.get(b"x-real-ip", b"").decode() or (scope.get("client") or ("?",))[0]
        key = f"rl:{client}:{int(time.time() // 60)}"
        try:
            redis = get_redis()
            count = await redis.incr(key)
            if count == 1:
                await redis.expire(key, 61)
        except Exception:
            log.warning("rate limit store unavailable")
            count = 0
        if count > self.per_minute:
            response = JSONResponse(
                {"error": {"code": "rate_limited", "message": "Too many requests"}},
                status_code=429,
                headers={"Retry-After": "60"},
            )
            await response(scope, receive, send)
            return
        await self.app(scope, receive, send)
