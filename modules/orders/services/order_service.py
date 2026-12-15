"""Use cases of the orders module. One method per action; starts and ends the
transaction; records events that are published after the commit."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from core.base.helpers import Money
from core.documents.numbering import next_number
from core.event_bus import commit_and_publish, record
from core.pagination import CursorPage
from core.security.dependencies import CurrentUser
from modules.orders.contracts.schemas import OrderCreate, OrderPublic, OrderSummary, OrderUpdate
from modules.orders.domain import rules
from modules.orders.domain.exceptions import OrderNotFoundError
from modules.orders.domain.models import Order, OrderLine
from modules.orders.domain.value_objects import OrderStatus
from modules.orders.events.order_events import OrderCancelled, OrderCreated
from modules.orders.extensions import pricing_for
from modules.orders.infrastructure.repository import OrderRepository
from modules.orders.permissions import record_filters

NUMBER_PREFIX = "ORD"


class OrderService:
    def __init__(self, session: AsyncSession, user: CurrentUser) -> None:
        self.session = session
        self.user = user
        self.repo = OrderRepository(session)

    async def _get(self, order_id: uuid.UUID) -> Order:
        stmt = record_filters.apply(self.repo.with_lines().where(Order.id == order_id), self.user)
        order = await self.session.scalar(stmt)
        if order is None:
            raise OrderNotFoundError()
        return order

    async def create(self, data: OrderCreate) -> OrderPublic:
        pricing = pricing_for(self.user.tenant_id)
        lines = [
            OrderLine(
                tenant_id=self.user.tenant_id,
                position=i,
                item_name=line.item_name,
                qty=line.qty,
                rate=Money(line.rate),
                amount=pricing.line_amount(line.qty, Money(line.rate)),
            )
            for i, line in enumerate(data.lines)
        ]
        order = Order(
            tenant_id=self.user.tenant_id,
            number=await next_number(self.session, NUMBER_PREFIX),
            status=OrderStatus.PENDING_PAYMENT,
            customer_id=data.customer_id,
            created_by=self.user.id,
            notes=data.notes,
            lines=lines,
            total=rules.order_total(line.amount for line in lines),
        )
        self.repo.add(order)
        await self.session.flush()
        record(
            self.session,
            OrderCreated(order.tenant_id, order.id, order.number, order.total.poisha),
        )
        await commit_and_publish(self.session)
        return OrderPublic.model_validate(await self._get(order.id))

    async def get(self, order_id: uuid.UUID) -> OrderPublic:
        return OrderPublic.model_validate(await self._get(order_id))

    async def list(self, cursor: str | None, limit: int) -> CursorPage[OrderPublic]:
        stmt = record_filters.apply(self.repo.with_lines(), self.user)
        rows, next_cursor = await self.repo.list_page(cursor, limit, stmt)
        return CursorPage[OrderPublic](
            items=[OrderPublic.model_validate(r) for r in rows], next_cursor=next_cursor
        )

    async def update(self, order_id: uuid.UUID, data: OrderUpdate) -> OrderPublic:
        order = await self._get(order_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(order, field, value)
        await commit_and_publish(self.session)
        return OrderPublic.model_validate(await self._get(order_id))

    async def cancel(self, order_id: uuid.UUID) -> OrderPublic:
        order = await self._get(order_id)
        order.cancel()
        record(self.session, OrderCancelled(order.tenant_id, order.id))
        await commit_and_publish(self.session)
        return OrderPublic.model_validate(await self._get(order_id))

    # ── OrdersAPI (contracts/api.py): what other modules may call ──

    async def get_order_summary(self, order_id: uuid.UUID) -> OrderSummary | None:
        try:
            return OrderSummary.model_validate(await self._get(order_id))
        except OrderNotFoundError:
            return None

    async def order_exists(self, order_id: uuid.UUID) -> bool:
        return await self.get_order_summary(order_id) is not None
