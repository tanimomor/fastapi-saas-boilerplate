"""FastAPI dependencies: who is calling, and may they do this?

@router.post("/{id}/cancel", dependencies=[Depends(require_permission("Order", "cancel"))])
"""

import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from core.exceptions import ForbiddenError, UnauthorizedError
from core.security import permission_cache
from core.security.jwt import decode_token
from core.tenancy.context import get_tenant_slug, set_tenant

bearer = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class CurrentUser:
    id: uuid.UUID
    tenant_id: uuid.UUID
    roles: list[str]
    plan: str = "free"  # the tenant's subscription plan, for feature flags
    permissions: set[str] = field(default_factory=set)

    def can(self, resource: str, action: str) -> bool:
        return permission_cache.allows(self.permissions, resource, action)


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> CurrentUser:
    if credentials is None:
        raise UnauthorizedError("not_signed_in")
    claims = decode_token(credentials.credentials)
    slug = get_tenant_slug()
    if slug and claims.get("tenant_slug") and claims["tenant_slug"] != slug:
        raise ForbiddenError("wrong_tenant")
    tenant_id = uuid.UUID(str(claims["tid"]))
    set_tenant(tenant_id)
    roles = [str(r) for r in claims.get("roles", [])]
    return CurrentUser(
        id=uuid.UUID(str(claims["sub"])),
        tenant_id=tenant_id,
        roles=roles,
        plan=str(claims.get("plan", "free")),
        permissions=await permission_cache.permissions_of(tenant_id, roles),
    )


CurrentUserDep = Annotated[CurrentUser, Depends(get_current_user)]


def require_permission(resource: str, action: str) -> Callable[..., Awaitable[CurrentUser]]:
    async def checker(user: CurrentUserDep) -> CurrentUser:
        if not user.can(resource, action):
            raise ForbiddenError("permission_denied", permission=f"{resource}:{action}")
        return user

    return checker
