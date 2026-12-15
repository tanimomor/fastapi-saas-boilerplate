"""Clears the tenant at the start of every request, and reads the subdomain
(acme.example.com -> "acme"). The tenant id itself comes from the signed
token in get_current_user, which also checks it matches this subdomain."""

from starlette.types import ASGIApp, Receive, Scope, Send

from core.tenancy.context import set_tenant, set_tenant_slug

IGNORED_SUBDOMAINS = {"www", "api", "localhost", "127", "testserver"}


class TenantMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] in ("http", "websocket"):
            set_tenant(None)
            set_tenant_slug(_subdomain(scope))
        await self.app(scope, receive, send)


def _subdomain(scope: Scope) -> str | None:
    host = dict(scope.get("headers") or []).get(b"host", b"").decode().split(":")[0]
    parts = host.split(".")
    if len(parts) < 3 or parts[0] in IGNORED_SUBDOMAINS:
        return None
    return parts[0]
