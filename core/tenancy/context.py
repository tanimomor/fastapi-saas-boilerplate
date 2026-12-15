"""The tenant (shop / client company) of the current request or job."""

import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar, Token

from core.exceptions import UnauthorizedError

_current_tenant: ContextVar[uuid.UUID | None] = ContextVar("current_tenant", default=None)
_current_slug: ContextVar[str | None] = ContextVar("current_tenant_slug", default=None)


def get_tenant() -> uuid.UUID | None:
    return _current_tenant.get()


def require_tenant() -> uuid.UUID:
    tenant = _current_tenant.get()
    if tenant is None:
        raise UnauthorizedError("tenant_required")
    return tenant


def set_tenant(tenant_id: uuid.UUID | None) -> None:
    _current_tenant.set(tenant_id)


def get_tenant_slug() -> str | None:
    return _current_slug.get()


def set_tenant_slug(slug: str | None) -> None:
    _current_slug.set(slug)


def push_tenant(tenant_id: uuid.UUID | None) -> Token[uuid.UUID | None]:
    """Set the tenant and get a token to restore the previous one with pop_tenant()."""
    return _current_tenant.set(tenant_id)


def pop_tenant(token: Token[uuid.UUID | None]) -> None:
    _current_tenant.reset(token)


@contextmanager
def tenant_scope(tenant_id: uuid.UUID) -> Iterator[None]:
    """For jobs and scripts: run a block as one tenant."""
    token = _current_tenant.set(tenant_id)
    try:
        yield
    finally:
        _current_tenant.reset(token)
