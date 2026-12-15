"""Shared columns of business documents (order, sale, purchase, quotation ...)
and of their lines. A module's table adds its own columns on top.

    class Order(DocumentMixin, BaseEntity): ...
    class OrderLine(DocumentLineMixin, BaseEntity): ...
"""

from datetime import date

from sqlalchemy import Date, String, func
from sqlalchemy.orm import Mapped, mapped_column

from core.base.helpers import Money, MoneyType


class DocumentMixin:
    number: Mapped[str] = mapped_column(String(40), index=True)
    posting_date: Mapped[date] = mapped_column(Date, server_default=func.current_date())
    status: Mapped[str] = mapped_column(String(30), index=True)
    total: Mapped[Money] = mapped_column(MoneyType, default=Money.zero)
    notes: Mapped[str | None] = mapped_column(String(1000), default=None)


class DocumentLineMixin:
    position: Mapped[int] = mapped_column(default=0)
    item_name: Mapped[str] = mapped_column(String(200))
    qty: Mapped[int]
    rate: Mapped[Money] = mapped_column(MoneyType)
    amount: Mapped[Money] = mapped_column(MoneyType)
