"""Test setup: a real PostgreSQL (TEST_DATABASE_URL), a fake Redis, Celery tasks
run inline, and tokens signed with a key made for the test run."""

import os
import uuid
from collections.abc import AsyncIterator, Callable
from datetime import UTC, datetime, timedelta
from typing import Any

os.environ["ENVIRONMENT"] = "test"
os.environ["DATABASE_URL"] = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+asyncpg://postgres:postgres@localhost:5432/app_test"
)

import fakeredis
import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from httpx import ASGITransport, AsyncClient

_private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
PRIVATE_PEM = _private_key.private_bytes(
    serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()
).decode()
os.environ["AUTH_PUBLIC_KEY"] = (
    _private_key.public_key()
    .public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)
    .decode()
)

from core.redis import set_redis  # noqa: E402

fake_redis = fakeredis.FakeAsyncRedis(decode_responses=True)
set_redis(fake_redis)

from core.base.model import Base  # noqa: E402
from core.db import engine  # noqa: E402
from core.security import permission_cache  # noqa: E402
from main import app  # noqa: E402

# Role -> permissions, as the auth service would send them.
MATRIX: dict[str, set[str]] = {
    "Admin": {"*"},
    "Sales Manager": {"Order:read", "Order:read_all", "Order:create", "Order:cancel", "AI:use"},
    "Sales User": {"Order:read", "Order:create"},
    "Viewer": {"Order:read"},
}


async def _matrix(tenant_id: uuid.UUID) -> dict[str, set[str]]:
    return MATRIX


permission_cache.set_loader(_matrix)


@pytest.fixture(scope="session", autouse=True)
async def database() -> AsyncIterator[None]:
    if os.environ.get("E2E_BASE_URL"):  # e2e tests talk to a running stack instead
        yield
        return
    tables = [t for t in Base.metadata.sorted_tables if not t.info.get("requires_extension")]
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all, tables=tables)
        await conn.run_sync(Base.metadata.create_all, tables=tables)
    yield
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all, tables=tables)


@pytest.fixture(autouse=True)
async def clean_redis() -> None:
    await fake_redis.flushall()


@pytest.fixture
async def client() -> AsyncIterator[AsyncClient]:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
        yield c


def make_token(
    user_id: uuid.UUID,
    tenant_id: uuid.UUID,
    roles: list[str],
    plan: str = "pro",
    expires_in: timedelta = timedelta(minutes=10),
) -> str:
    claims: dict[str, Any] = {
        "sub": str(user_id),
        "tid": str(tenant_id),
        "roles": roles,
        "plan": plan,
        "exp": datetime.now(UTC) + expires_in,
    }
    return jwt.encode(claims, PRIVATE_PEM, algorithm="RS256")


AuthFactory = Callable[..., dict[str, str]]


@pytest.fixture
def auth() -> AuthFactory:
    """auth(roles=[...], tenant=..., user=..., plan=...) -> headers for that user."""

    def build(
        roles: list[str] | None = None,
        tenant: uuid.UUID | None = None,
        user: uuid.UUID | None = None,
        plan: str = "pro",
    ) -> dict[str, str]:
        token = make_token(user or uuid.uuid4(), tenant or uuid.uuid4(), roles or ["Admin"], plan)
        return {"Authorization": f"Bearer {token}"}

    return build
