"""Idempotency-Key: the same POST sent twice (a retry, a POS syncing after being
offline, a double click) does the work once and gets the same answer back.

The client sends a unique key per action. The first response is kept for 24 hours;
a repeat gets it again; a repeat that arrives while the first still runs gets 409.
"""

import hashlib
import json
import logging

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from core.redis import get_redis

log = logging.getLogger(__name__)

METHODS = {"POST", "PUT", "PATCH"}
TTL_SECONDS = 24 * 60 * 60
IN_PROGRESS = "__in_progress__"


class IdempotencyMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        key = request.headers.get("idempotency-key")
        if request.method not in METHODS or not key:
            return await call_next(request)

        # Keys are per caller: two users can never see each other's stored answer.
        caller = request.headers.get("authorization", "")
        raw = f"{caller}|{request.method}|{request.url.path}|{key}".encode()
        store_key = "idem:" + hashlib.sha256(raw).hexdigest()
        redis = get_redis()

        try:
            claimed = await redis.set(store_key, IN_PROGRESS, nx=True, ex=TTL_SECONDS)
        except Exception:
            log.warning("idempotency store unavailable")
            return await call_next(request)

        if not claimed:
            stored = await redis.get(store_key)
            if stored is None:  # expired a moment ago: treat as a new request
                return await call_next(request)
            if stored == IN_PROGRESS:
                return JSONResponse(
                    {"error": {"code": "request_in_progress", "message": "Still running"}},
                    status_code=409,
                )
            saved = json.loads(stored)
            return Response(
                content=saved["body"].encode(),
                status_code=saved["status"],
                media_type=saved["media_type"],
                headers={"Idempotent-Replayed": "true"},
            )

        response = await call_next(request)
        body = b"".join([chunk async for chunk in response.body_iterator])  # type: ignore[attr-defined]
        if response.status_code >= 500:
            await redis.delete(store_key)  # let the client retry a server error
        else:
            saved_value = {
                "status": response.status_code,
                "body": body.decode(),
                "media_type": response.media_type,
            }
            await redis.set(store_key, json.dumps(saved_value), ex=TTL_SECONDS)
        return Response(
            content=body,
            status_code=response.status_code,
            headers=dict(response.headers),
            media_type=response.media_type,
        )
