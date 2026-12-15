"""End-to-end: talks over HTTP to a running stack (docker compose up), the way a
browser or app would. Skipped unless E2E_BASE_URL is set.

    E2E_BASE_URL=http://localhost E2E_TOKEN=<token from your auth service> \\
        uv run pytest tests/e2e

The token's roles need Order:create, Order:read and Order:cancel.
"""

import os
import uuid

import httpx
import pytest

BASE_URL = os.environ.get("E2E_BASE_URL")
TOKEN = os.environ.get("E2E_TOKEN")

pytestmark = pytest.mark.skipif(not BASE_URL, reason="E2E_BASE_URL not set")


@pytest.fixture
async def api() -> httpx.AsyncClient:
    assert BASE_URL
    return httpx.AsyncClient(base_url=BASE_URL, timeout=10)


async def test_health(api: httpx.AsyncClient) -> None:
    response = await api.get("/health")
    assert response.status_code == 200
    assert response.json()["database"] == "ok"


async def test_api_needs_a_token(api: httpx.AsyncClient) -> None:
    assert (await api.get("/api/v1/orders")).status_code == 401


@pytest.mark.skipif(not TOKEN, reason="E2E_TOKEN not set")
async def test_order_flow(api: httpx.AsyncClient) -> None:
    headers = {"Authorization": f"Bearer {TOKEN}", "Idempotency-Key": uuid.uuid4().hex}
    body = {
        "customer_id": str(uuid.uuid4()),
        "lines": [{"item_name": "E2E item", "qty": 2, "rate": 1500}],
    }
    created = await api.post("/api/v1/orders", json=body, headers=headers)
    assert created.status_code == 201, created.text
    order = created.json()
    assert order["total"] == 3000

    replay = await api.post("/api/v1/orders", json=body, headers=headers)
    assert replay.json()["id"] == order["id"]  # same key, same order

    auth = {"Authorization": f"Bearer {TOKEN}"}
    fetched = await api.get(f"/api/v1/orders/{order['id']}", headers=auth)
    assert fetched.json()["number"] == order["number"]

    cancelled = await api.post(f"/api/v1/orders/{order['id']}/cancel", headers=auth)
    assert cancelled.json()["status"] == "cancelled"
