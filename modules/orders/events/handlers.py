"""What to do when an order event happens. Slow work goes to Celery."""

import logging

from core import event_bus
from modules.orders.events.order_events import OrderCancelled, OrderCreated
from modules.orders.tasks import send_order_confirmation

log = logging.getLogger(__name__)


async def on_order_created(event: OrderCreated) -> None:
    send_order_confirmation.delay(str(event.order_id))


async def on_order_cancelled(event: OrderCancelled) -> None:
    log.info("order cancelled", extra={"event": "order_cancelled"})


def register() -> None:
    event_bus.subscribe(OrderCreated, on_order_created)
    event_bus.subscribe(OrderCancelled, on_order_cancelled)
