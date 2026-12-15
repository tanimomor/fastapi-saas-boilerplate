"""GET /health: what Docker, Nginx and the load balancer check."""

import logging

from fastapi import APIRouter, Response
from sqlalchemy import text

from core.db import SessionLocal
from core.redis import get_redis

log = logging.getLogger(__name__)
router = APIRouter(tags=["health"])


@router.get("/health")
async def health(response: Response) -> dict[str, str]:
    checks = {"database": "ok", "redis": "ok"}
    try:
        async with SessionLocal() as session:
            await session.execute(text("SELECT 1"))
    except Exception:
        log.exception("health: database down")
        checks["database"] = "down"
    try:
        await get_redis().ping()
    except Exception:
        checks["redis"] = "down"
    if checks["database"] != "ok":
        response.status_code = 503
        return {"status": "down", **checks}
    return {"status": "ok" if checks["redis"] == "ok" else "degraded", **checks}
