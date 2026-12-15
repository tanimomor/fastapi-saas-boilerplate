import uuid
from datetime import UTC, datetime, timedelta

from httpx import AsyncClient
from sqlalchemy import update

from core.db import SessionLocal
from modules.orders.domain.models import Order
from modules.orders.tasks import _cancel_unpaid
from tests.conftest import AuthFactory


async def test_unpaid_orders_older_than_a_day_are_cancelled(
    client: AsyncClient, auth: AuthFactory
) -> None:
    headers = auth(tenant=uuid.uuid4())
    body = {
        "customer_id": str(uuid.uuid4()),
        "lines": [{"item_name": "Tea", "qty": 1, "rate": 100}],
    }
    old = (await client.post("/api/v1/orders", json=body, headers=headers)).json()
    new = (await client.post("/api/v1/orders", json=body, headers=headers)).json()

    async with SessionLocal() as db:
        await db.execute(
            update(Order)
            .where(Order.id == uuid.UUID(old["id"]))
            .values(created_at=datetime.now(UTC) - timedelta(days=2))
        )
        await db.commit()

    assert await _cancel_unpaid() >= 1
    assert (await client.get(f"/api/v1/orders/{old['id']}", headers=headers)).json()[
        "status"
    ] == "cancelled"
    assert (await client.get(f"/api/v1/orders/{new['id']}", headers=headers)).json()[
        "status"
    ] == "pending_payment"
