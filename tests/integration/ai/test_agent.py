import uuid
from typing import Any

from httpx import AsyncClient

from modules.ai.llm.client import ChatResult, Message, ToolCall, set_llm
from tests.conftest import AuthFactory


class FakeLLM:
    """Calls get_order_summary on the first turn, then answers from the tool result."""

    async def chat(
        self, messages: list[Message], tools: list[dict[str, Any]] | None = None
    ) -> ChatResult:
        if messages[-1]["role"] == "user":
            order_id = messages[-1]["content"].split()[-1]
            return ChatResult(None, [ToolCall("c1", "get_order_summary", {"order_id": order_id})])
        return ChatResult(content=f"Tool said: {messages[-1]['content']}")

    async def embed(self, texts: list[str]) -> list[list[float]]:
        return [[0.0] * 3 for _ in texts]


async def test_agent_reads_an_order_through_the_orders_contract(
    client: AsyncClient, auth: AuthFactory
) -> None:
    set_llm(FakeLLM())
    headers = auth(["Sales Manager"], tenant=uuid.uuid4())
    body = {
        "customer_id": str(uuid.uuid4()),
        "lines": [{"item_name": "Tea", "qty": 2, "rate": 500}],
    }
    order = (await client.post("/api/v1/orders", json=body, headers=headers)).json()

    response = await client.post(
        "/api/v1/ai/chat", json={"question": f"Status of {order['id']}"}, headers=headers
    )
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["tool_calls"][0]["name"] == "get_order_summary"
    assert order["number"] in result["answer"]
    assert "pending_payment" in result["answer"]


async def test_ai_needs_its_own_permission(client: AsyncClient, auth: AuthFactory) -> None:
    response = await client.post(
        "/api/v1/ai/chat", json={"question": "hi"}, headers=auth(["Sales User"])
    )
    assert response.status_code == 403


async def test_forecast_endpoint(client: AsyncClient, auth: AuthFactory) -> None:
    history = [{"day": f"2026-01-{d:02d}", "qty": 4} for d in range(1, 15)]
    response = await client.post(
        "/api/v1/ai/forecast", json={"history": history, "days": 3}, headers=auth()
    )
    assert response.status_code == 200, response.text
    assert response.json()["forecast"] == [4.0, 4.0, 4.0]
