"""Money in whole poisha (1 taka = 100 poisha), and its database column type."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from typing import Annotated, Any

from pydantic import BeforeValidator, Field
from sqlalchemy import BigInteger
from sqlalchemy.types import TypeDecorator

# ─────────────────────────── Money ───────────────────────────

_HUNDRED = Decimal(100)
_ONE = Decimal(1)


@dataclass(frozen=True, slots=True, order=True)
class Money:
    """An amount of money in whole poisha (1 taka = 100 poisha).

    Never a float: 0.1 + 0.2 != 0.3 in floats, but 10 + 20 == 30 in integers.
    """

    poisha: int

    def __post_init__(self) -> None:
        if isinstance(self.poisha, bool) or not isinstance(self.poisha, int):
            raise TypeError("Money must be a whole number of poisha")

    # ── making one ──
    @classmethod
    def zero(cls) -> Money:
        return cls(0)

    @classmethod
    def from_taka(cls, value: str | int | Decimal) -> Money:
        """'1250.50' -> Money(125050).
        More than 2 decimal places is an error, not a silent round."""
        if isinstance(value, float):
            raise TypeError("Pass taka as str, int or Decimal, never float")
        poisha = Decimal(str(value)) * _HUNDRED
        if poisha != poisha.to_integral_value():
            raise ValueError(f"{value} has more than 2 decimal places")
        return cls(int(poisha))

    # ── arithmetic ──
    def __add__(self, other: Money) -> Money:
        return Money(self.poisha + other.poisha)

    def __sub__(self, other: Money) -> Money:
        return Money(self.poisha - other.poisha)

    def __neg__(self) -> Money:
        return Money(-self.poisha)

    def times(self, qty: int) -> Money:
        """Unit price × quantity."""
        return Money(self.poisha * qty)

    def percent(self, rate: str | int | Decimal) -> Money:
        """15% of 333 taka -> 49.95 taka. Half a poisha rounds away from zero."""
        value = Decimal(self.poisha) * Decimal(str(rate)) / _HUNDRED
        return Money(int(value.quantize(_ONE, rounding=ROUND_HALF_UP)))

    def split(self, parts: int) -> list[Money]:
        """1000 taka in 3 parts -> 333.34 + 333.33 + 333.33.
        The parts always add up to the whole."""
        if parts < 1:
            raise ValueError("parts must be 1 or more")
        sign = -1 if self.poisha < 0 else 1
        base, extra = divmod(abs(self.poisha), parts)
        return [Money(sign * (base + (1 if i < extra else 0))) for i in range(parts)]

    # ── reading ──
    def to_taka(self) -> Decimal:
        return (Decimal(self.poisha) / _HUNDRED).quantize(Decimal("0.01"))

    def is_zero(self) -> bool:
        return self.poisha == 0

    def __str__(self) -> str:
        sign = "-" if self.poisha < 0 else ""
        return f"{sign}৳{abs(self.to_taka()):,.2f}"


class MoneyType(TypeDecorator[Money]):
    """Stores Money as a BIGINT of poisha: `price: Mapped[Money] = mapped_column(MoneyType)`."""

    impl = BigInteger
    cache_ok = True

    def process_bind_param(self, value: Money | None, dialect: Any) -> int | None:
        return None if value is None else value.poisha

    def process_result_value(self, value: int | Decimal | None, dialect: Any) -> Money | None:
        # SUM() over BIGINT comes back from PostgreSQL as NUMERIC (Decimal).
        return None if value is None else Money(int(value))


def _to_poisha(value: object) -> object:
    return value.poisha if isinstance(value, Money) else value


# For Pydantic schemas: a Money field read from a model comes out as whole poisha.
Poisha = Annotated[int, BeforeValidator(_to_poisha), Field(description="Amount in poisha")]
