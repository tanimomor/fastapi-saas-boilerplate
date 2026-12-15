import uuid

from httpx import AsyncClient

from tests.conftest import AuthFactory

URL = "/api/v1/orders"


def order_body() -> dict[str, object]:
    return {
        "customer_id": str(uuid.uuid4()),
        "lines": [
            {"item_name": "Tea", "qty": 3, "rate": 9950},
            {"item_name": "Sugar", "qty": 1, "rate": 1000},
        ],
    }


async def test_create_order_works_out_the_total_and_number(
    client: AsyncClient, auth: AuthFactory
) -> None:
    response = await client.post(URL, json=order_body(), headers=auth(["Sales User"]))
    assert response.status_code == 201, response.text
    order = response.json()
    assert order["total"] == 30850
    assert order["status"] == "pending_payment"
    assert order["number"].startswith("ORD-")
    assert order["number"].endswith("-00001")
    assert [line["amount"] for line in order["lines"]] == [29850, 1000]


async def test_numbers_count_per_tenant(client: AsyncClient, auth: AuthFactory) -> None:
    tenant_a, tenant_b = uuid.uuid4(), uuid.uuid4()
    first = await client.post(URL, json=order_body(), headers=auth(tenant=tenant_a))
    second = await client.post(URL, json=order_body(), headers=auth(tenant=tenant_a))
    other = await client.post(URL, json=order_body(), headers=auth(tenant=tenant_b))
    assert first.json()["number"].endswith("-00001")
    assert second.json()["number"].endswith("-00002")
    assert other.json()["number"].endswith("-00001")


async def test_a_tenant_never_sees_another_tenants_order(
    client: AsyncClient, auth: AuthFactory
) -> None:
    created = await client.post(URL, json=order_body(), headers=auth())
    response = await client.get(f"{URL}/{created.json()['id']}", headers=auth())
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "orders.not_found"


async def test_without_read_all_a_user_sees_only_own_orders(
    client: AsyncClient, auth: AuthFactory
) -> None:
    tenant, me, colleague = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    mine = auth(["Sales User"], tenant, me)
    await client.post(URL, json=order_body(), headers=mine)
    await client.post(URL, json=order_body(), headers=auth(["Sales User"], tenant, colleague))

    assert len((await client.get(URL, headers=mine)).json()["items"]) == 1
    manager = auth(["Sales Manager"], tenant)
    assert len((await client.get(URL, headers=manager)).json()["items"]) == 2


async def test_missing_permission_is_403(client: AsyncClient, auth: AuthFactory) -> None:
    response = await client.post(URL, json=order_body(), headers=auth(["Viewer"]))
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "permission_denied"


async def test_no_token_is_401(client: AsyncClient) -> None:
    assert (await client.get(URL)).status_code == 401


async def test_cancel_then_cancel_again_is_a_conflict_in_bangla(
    client: AsyncClient, auth: AuthFactory
) -> None:
    headers = auth(["Sales Manager"])
    order_id = (await client.post(URL, json=order_body(), headers=headers)).json()["id"]
    first = await client.post(f"{URL}/{order_id}/cancel", headers=headers)
    assert first.json()["status"] == "cancelled"
    second = await client.post(
        f"{URL}/{order_id}/cancel", headers={**headers, "Accept-Language": "bn"}
    )
    assert second.status_code == 409
    assert second.json()["error"]["message"] == "cancelled অবস্থার অর্ডার cancelled করা যায় না"


async def test_cursor_pagination_walks_all_orders_newest_first(
    client: AsyncClient, auth: AuthFactory
) -> None:
    headers = auth(tenant=uuid.uuid4())
    numbers = [
        (await client.post(URL, json=order_body(), headers=headers)).json()["number"]
        for _ in range(5)
    ]
    seen: list[str] = []
    cursor = None
    while True:
        params = {"limit": 2} | ({"cursor": cursor} if cursor else {})
        page = (await client.get(URL, params=params, headers=headers)).json()
        seen += [o["number"] for o in page["items"]]
        cursor = page["next_cursor"]
        if cursor is None:
            break
    assert seen == list(reversed(numbers))


async def test_same_idempotency_key_creates_one_order(
    client: AsyncClient, auth: AuthFactory
) -> None:
    headers = {**auth(tenant=uuid.uuid4()), "Idempotency-Key": "sale-42"}
    body = order_body()
    first = await client.post(URL, json=body, headers=headers)
    again = await client.post(URL, json=body, headers=headers)
    assert first.status_code == again.status_code == 201
    assert again.headers["Idempotent-Replayed"] == "true"
    assert again.json()["id"] == first.json()["id"]
    assert len((await client.get(URL, headers=headers)).json()["items"]) == 1
