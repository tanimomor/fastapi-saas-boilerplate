"""What other modules may ask the orders module. They import only this Protocol
and get the implementation through core.modules.resolve(OrdersAPI)."""

import uuid
from typing import Protocol

from modules.orders.contracts.schemas import OrderSummary


class OrdersAPI(Protocol):
    async def get_order_summary(self, order_id: uuid.UUID) -> OrderSummary | None: ...

    async def order_exists(self, order_id: uuid.UUID) -> bool: ...
