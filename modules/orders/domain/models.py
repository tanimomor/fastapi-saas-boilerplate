"""Tables of this module, with the rules that belong to one order."""

import uuid

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from core.base.model import BaseEntity
from core.documents.models import DocumentLineMixin, DocumentMixin
from modules.orders.domain import rules
from modules.orders.domain.value_objects import OrderStatus


class Order(DocumentMixin, BaseEntity):
    __tablename__ = "orders"

    customer_id: Mapped[uuid.UUID] = mapped_column(index=True)
    created_by: Mapped[uuid.UUID] = mapped_column(index=True)
    status: Mapped[str] = mapped_column(String(30), default=OrderStatus.PENDING_PAYMENT, index=True)

    lines: Mapped[list["OrderLine"]] = relationship(
        back_populates="order", cascade="all, delete-orphan", order_by="OrderLine.position"
    )

    def change_status(self, new: OrderStatus) -> None:
        rules.ensure_can_change(OrderStatus(self.status), new)
        self.status = new

    def cancel(self) -> None:
        self.change_status(OrderStatus.CANCELLED)

    def mark_paid(self) -> None:
        self.change_status(OrderStatus.PAID)


class OrderLine(DocumentLineMixin, BaseEntity):
    __tablename__ = "order_lines"

    order_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"))
    order: Mapped[Order] = relationship(back_populates="lines")
