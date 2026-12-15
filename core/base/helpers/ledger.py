"""Ledger rows: a balance is the sum of rows that are only ever added."""

from __future__ import annotations

import uuid
from typing import Any, ClassVar

from sqlalchemy import String, Uuid, event, func, inspect, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import InstrumentedAttribute, Mapped, mapped_column

from .money import Money, MoneyType

# ─────────────────────────── Ledger ───────────────────────────


class AppendOnlyError(RuntimeError):
    """A ledger row was changed or deleted. Add a reversal row instead."""


class LedgerEntry:
    """Mixin for tables whose balance is the sum of their rows.

    Stock, what a customer owes, cash in a bank account: each event adds a row
    (+10 from a purchase, -3 from a sale). Nobody types a balance, and rows are
    never updated or deleted; a mistake is fixed by adding a reversal row.

        class StockMovement(LedgerEntry, BaseEntity):
            __tablename__ = "stock_movements"
            amount_field = "qty"
            product_id: Mapped[uuid.UUID]
            qty: Mapped[int]
    """

    # Which column the balance adds up (qty for stock, amount for money).
    amount_field: ClassVar[str] = "amount"

    # What caused this row: ("sale", <sale id>), ("purchase", <purchase id>) ...
    source_type: Mapped[str] = mapped_column(String(40))
    source_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    note: Mapped[str | None] = mapped_column(String(255), default=None)
    # Set on a reversal row: the id of the row it cancels.
    reverses_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, default=None)

    _not_copied: ClassVar[frozenset[str]] = frozenset(
        {"id", "created_at", "updated_at", "note", "reverses_id"}
    )

    def reversal(self, note: str | None = None) -> LedgerEntry:
        """A new row with the opposite amount, pointing back at this one."""
        cls = type(self)
        data = {
            attr.key: getattr(self, attr.key)
            for attr in inspect(cls).column_attrs
            if attr.key not in self._not_copied
        }
        data[self.amount_field] = -data[self.amount_field]
        return cls(**data, reverses_id=self.id, note=note)  # type: ignore[call-arg, attr-defined]

    @classmethod
    async def balance(cls, session: AsyncSession, *where: Any) -> Any:
        """Sum of the amount column for the rows that match, e.g.
        `await StockMovement.balance(db, StockMovement.product_id == pid)`.
        A Money column gives Money back; a number column gives a number.
        The tenant filter is added by core/tenancy like on every other query."""
        column: InstrumentedAttribute[Any] = getattr(cls, cls.amount_field)
        total = (await session.execute(select(func.sum(column)).where(*where))).scalar_one()
        if total is not None:
            return total
        return Money.zero() if isinstance(column.type, MoneyType) else 0


@event.listens_for(LedgerEntry, "before_update", propagate=True)
def _no_update(mapper: Any, connection: Any, target: LedgerEntry) -> None:
    raise AppendOnlyError(f"{type(target).__name__} rows are never changed; add a reversal row")


@event.listens_for(LedgerEntry, "before_delete", propagate=True)
def _no_delete(mapper: Any, connection: Any, target: LedgerEntry) -> None:
    raise AppendOnlyError(f"{type(target).__name__} rows are never deleted; add a reversal row")
