"""Load test: how many requests a second the API handles, and how slow it gets.

uv sync --group perf
E2E_TOKEN=<token> uv run locust -f tests/performance/locustfile.py --host http://localhost
# then open http://localhost:8089, pick the number of users, start
"""

import os
import uuid

from locust import HttpUser, between, task

TOKEN = os.environ.get("E2E_TOKEN", "")


class ShopUser(HttpUser):
    wait_time = between(0.5, 2)

    def on_start(self) -> None:
        self.client.headers["Authorization"] = f"Bearer {TOKEN}"

    @task(5)
    def list_orders(self) -> None:
        self.client.get("/api/v1/orders?limit=20", name="/orders [list]")

    @task(1)
    def create_order(self) -> None:
        self.client.post(
            "/api/v1/orders",
            json={
                "customer_id": str(uuid.uuid4()),
                "lines": [{"item_name": "Load test item", "qty": 1, "rate": 1000}],
            },
            headers={"Idempotency-Key": uuid.uuid4().hex},
            name="/orders [create]",
        )

    @task(1)
    def health(self) -> None:
        self.client.get("/health")
