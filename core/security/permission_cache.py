"""Role -> permission matrix of each tenant, kept in Redis.

The auth service owns the matrix and its admin screen (like Frappe's Role
Permission Manager). This service reads it once, keeps it for a while, and
drops it when the auth service sends PermissionsChanged.

A permission is "<Resource>:<action>", e.g. "Order:cancel". "*" allows everything.
"""

import json
import logging
import uuid
from collections.abc import Awaitable, Callable

import httpx

from core.config import settings
from core.redis import get_redis
from core.resilience import CircuitBreaker, retry

log = logging.getLogger(__name__)

Matrix = dict[str, set[str]]  # role -> permissions
Loader = Callable[[uuid.UUID], Awaitable[Matrix]]

# Resources and actions each module declares in setup(); sent to the auth service
# so its admin screen can list them.
registered_resources: dict[str, tuple[str, ...]] = {}


def register_resource(resource: str, actions: tuple[str, ...]) -> None:
    registered_resources[resource] = actions


_auth_breaker = CircuitBreaker("auth-service", failure_threshold=5, reset_after=30)


@retry(attempts=3, on=(httpx.TransportError, httpx.HTTPStatusError))
async def fetch_from_auth_service(tenant_id: uuid.UUID) -> Matrix:
    async def get() -> httpx.Response:
        async with httpx.AsyncClient(base_url=settings.auth_service_url, timeout=5) as client:
            response = await client.get(
                "/internal/permissions/matrix", params={"tenant": str(tenant_id)}
            )
            response.raise_for_status()
            return response

    response = await _auth_breaker.call(get)
    return {role: set(perms) for role, perms in response.json().items()}


_loader: Loader = fetch_from_auth_service


def set_loader(loader: Loader) -> None:
    """Tests (or a single-service setup) give their own source of the matrix."""
    global _loader
    _loader = loader


def _key(tenant_id: uuid.UUID) -> str:
    return f"perm:{tenant_id}"


async def get_matrix(tenant_id: uuid.UUID) -> Matrix:
    redis = get_redis()
    try:
        cached = await redis.get(_key(tenant_id))
        if cached:
            return {role: set(perms) for role, perms in json.loads(cached).items()}
    except Exception:
        log.warning("permission cache unavailable, loading directly")
    matrix = await _loader(tenant_id)
    try:
        payload = json.dumps({role: sorted(perms) for role, perms in matrix.items()})
        await redis.set(_key(tenant_id), payload, ex=settings.permission_cache_seconds)
    except Exception:
        log.warning("could not cache permissions")
    return matrix


async def invalidate(tenant_id: uuid.UUID) -> None:
    await get_redis().delete(_key(tenant_id))


async def permissions_of(tenant_id: uuid.UUID, roles: list[str]) -> set[str]:
    matrix = await get_matrix(tenant_id)
    allowed: set[str] = set()
    for role in roles:
        allowed |= matrix.get(role, set())
    return allowed


def allows(permissions: set[str], resource: str, action: str) -> bool:
    return "*" in permissions or f"{resource}:{action}" in permissions
