"""Business rules with no database and no FastAPI: easy to unit test."""

from collections.abc import Iterable

from core.base.helpers import Money
from modules.orders.domain.exceptions import InvalidStatusChangeError
from modules.orders.domain.value_objects import OrderStatus

ALLOWED: dict[OrderStatus, set[OrderStatus]] = {
    OrderStatus.PENDING_PAYMENT: {OrderStatus.PAID, OrderStatus.CANCELLED},
    OrderStatus.PAID: {OrderStatus.DELIVERED, OrderStatus.CANCELLED},
    OrderStatus.DELIVERED: set(),
    OrderStatus.CANCELLED: set(),
}


def ensure_can_change(current: OrderStatus, new: OrderStatus) -> None:
    if new not in ALLOWED[current]:
        raise InvalidStatusChangeError(current=current.value, new=new.value)


def line_amount(qty: int, rate: Money) -> Money:
    return rate.times(qty)


def order_total(amounts: Iterable[Money]) -> Money:
    total = Money.zero()
    for amount in amounts:
        total += amount
    return total
