"""Which order events reach the browser, and on which channel."""

from core.realtime.channels import forward
from modules.orders.events.order_events import OrderCancelled, OrderCreated


def register() -> None:
    forward(OrderCreated, "order.created", channel=lambda e: "orders")
    forward(OrderCancelled, "order.cancelled", channel=lambda e: f"order:{e.order_id}")
