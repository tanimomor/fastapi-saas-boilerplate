import uuid

from httpx import AsyncClient

from core.db import SessionLocal
from core.features.store import is_enabled, set_override
from tests.conftest import AuthFactory


async def test_plan_decides_unless_the_tenant_has_an_override() -> None:
    tenant = uuid.uuid4()
    async with SessionLocal() as db:
        assert await is_enabled(db, tenant, "pro", "ai_assistant") is True
        assert await is_enabled(db, tenant, "free", "ai_assistant") is False

        await set_override(db, tenant, "ai_assistant", enabled=True)  # a free trial
        assert await is_enabled(db, tenant, "free", "ai_assistant") is True

        await set_override(db, tenant, "ai_assistant", enabled=None)  # back to the plan
        assert await is_enabled(db, tenant, "free", "ai_assistant") is False


async def test_a_disabled_feature_is_403(client: AsyncClient, auth: AuthFactory) -> None:
    response = await client.post(
        "/api/v1/ai/chat",
        json={"question": "hi"},
        headers=auth(["Sales Manager"], plan="free"),
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "feature_disabled"
