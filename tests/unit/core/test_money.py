from decimal import Decimal

import pytest

from core.base.helpers import Money


def test_no_float_rounding_errors() -> None:
    assert Money.from_taka("0.1") + Money.from_taka("0.2") == Money.from_taka("0.3")


def test_from_taka_rejects_floats_and_extra_decimals() -> None:
    with pytest.raises(TypeError):
        Money.from_taka(1.5)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="more than 2 decimal places"):
        Money.from_taka("12.505")


def test_percent_rounds_half_up() -> None:
    assert Money.from_taka(333).percent(15) == Money(4995)
    assert Money(5).percent(10) == Money(1)


def test_split_always_adds_up() -> None:
    parts = Money.from_taka(1000).split(3)
    assert [p.poisha for p in parts] == [33334, 33333, 33333]
    assert sum(p.poisha for p in Money(-100).split(3)) == -100


def test_display() -> None:
    assert str(Money(125050)) == "৳1,250.50"
    assert str(-Money(125050)) == "-৳1,250.50"
    assert Money(125050).to_taka() == Decimal("1250.50")
