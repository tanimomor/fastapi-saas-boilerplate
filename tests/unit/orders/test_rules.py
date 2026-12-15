import pytest

from core.base.helpers import Money
from modules.orders.domain.exceptions import InvalidStatusChangeError
from modules.orders.domain.rules import ensure_can_change, line_amount, order_total
from modules.orders.domain.value_objects import OrderStatus


def test_pending_order_can_be_paid_or_cancelled() -> None:
    ensure_can_change(OrderStatus.PENDING_PAYMENT, OrderStatus.PAID)
    ensure_can_change(OrderStatus.PENDING_PAYMENT, OrderStatus.CANCELLED)


@pytest.mark.parametrize("final", [OrderStatus.DELIVERED, OrderStatus.CANCELLED])
def test_final_states_cannot_change(final: OrderStatus) -> None:
    with pytest.raises(InvalidStatusChangeError):
        ensure_can_change(final, OrderStatus.PAID)


def test_delivered_order_cannot_be_cancelled() -> None:
    with pytest.raises(InvalidStatusChangeError) as err:
        ensure_can_change(OrderStatus.DELIVERED, OrderStatus.CANCELLED)
    assert err.value.params == {"current": "delivered", "new": "cancelled"}


def test_total_adds_line_amounts() -> None:
    amounts = [line_amount(3, Money.from_taka("99.50")), line_amount(1, Money.from_taka(10))]
    assert order_total(amounts) == Money.from_taka("308.50")
