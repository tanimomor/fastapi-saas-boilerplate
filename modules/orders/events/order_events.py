"""What happened to an order, inside this app (core/event_bus.py)."""

import uuid
from dataclasses import dataclass


@dataclass(frozen=True)
class OrderCreated:
    tenant_id: uuid.UUID
    order_id: uuid.UUID
    number: str
    total_poisha: int


@dataclass(frozen=True)
class OrderCancelled:
    tenant_id: uuid.UUID
    order_id: uuid.UUID


@dataclass(frozen=True)
class OrderPaid:
    tenant_id: uuid.UUID
    order_id: uuid.UUID
