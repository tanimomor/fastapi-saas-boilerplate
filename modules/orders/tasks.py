"""Background jobs of this module (Celery). Pass ids, not objects; make every
task safe to run twice."""

import asyncio
import logging
from datetime import UTC, datetime, timedelta

from sqlalchemy import select

from core.celery_app import celery
from core.db import SessionLocal
from modules.orders.domain.models import Order
from modules.orders.domain.value_objects import OrderStatus

log = logging.getLogger(__name__)

UNPAID_LIMIT = timedelta(hours=24)


@celery.task(name="orders.send_order_confirmation")
def send_order_confirmation(order_id: str) -> None:
    log.info("order confirmation queued", extra={"event": "order_confirmation"})


@celery.task(name="orders.cancel_unpaid_orders")
def cancel_unpaid_orders() -> int:
    """Runs for all tenants (no tenant set, so no tenant filter)."""
    return asyncio.run(_cancel_unpaid())


async def _cancel_unpaid() -> int:
    cutoff = datetime.now(UTC) - UNPAID_LIMIT
    async with SessionLocal() as session:
        orders = (
            await session.scalars(
                select(Order)
                .where(Order.status == OrderStatus.PENDING_PAYMENT, Order.created_at < cutoff)
                .with_for_update(skip_locked=True)
            )
        ).all()
        for order in orders:
            order.cancel()
        await session.commit()
    return len(orders)


celery.conf.beat_schedule["orders.cancel_unpaid_orders"] = {
    "task": "orders.cancel_unpaid_orders",
    "schedule": 600.0,  # every 10 minutes
}
