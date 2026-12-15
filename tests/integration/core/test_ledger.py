import uuid

import pytest
from sqlalchemy.orm import Mapped, mapped_column

from core.base.helpers import AppendOnlyError, LedgerEntry, Money, MoneyType
from core.base.model import BaseEntity
from core.db import SessionLocal
from core.tenancy.context import tenant_scope


class StockMovement(LedgerEntry, BaseEntity):
    __tablename__ = "test_stock_movements"
    amount_field = "qty"
    product_id: Mapped[uuid.UUID]
    qty: Mapped[int]


class ClientEntry(LedgerEntry, BaseEntity):
    __tablename__ = "test_client_entries"
    client_id: Mapped[uuid.UUID]
    amount: Mapped[Money] = mapped_column(MoneyType)


def _row(tenant: uuid.UUID, product: uuid.UUID, qty: int, source: str) -> StockMovement:
    return StockMovement(
        tenant_id=tenant, product_id=product, qty=qty, source_type=source, source_id=uuid.uuid4()
    )


async def test_balance_is_the_sum_and_reversal_cancels() -> None:
    tenant, product = uuid.uuid4(), uuid.uuid4()
    with tenant_scope(tenant):
        async with SessionLocal() as db:
            sale = _row(tenant, product, -3, "sale")
            db.add_all([_row(tenant, product, 10, "purchase"), sale])
            await db.commit()
            assert await StockMovement.balance(db, StockMovement.product_id == product) == 7

            db.add(sale.reversal(note="sale cancelled"))
            await db.commit()
            assert await StockMovement.balance(db, StockMovement.product_id == product) == 10


async def test_money_balance_comes_back_as_money() -> None:
    tenant, client_id = uuid.uuid4(), uuid.uuid4()
    with tenant_scope(tenant):
        async with SessionLocal() as db:
            db.add(
                ClientEntry(
                    tenant_id=tenant,
                    client_id=client_id,
                    amount=Money.from_taka(500),
                    source_type="sale",
                    source_id=uuid.uuid4(),
                )
            )
            await db.commit()
            assert await ClientEntry.balance(db, ClientEntry.client_id == client_id) == Money(50000)
            assert await ClientEntry.balance(db, ClientEntry.client_id == uuid.uuid4()) == Money(0)


async def test_rows_cannot_be_changed_or_deleted() -> None:
    tenant = uuid.uuid4()
    with tenant_scope(tenant):
        async with SessionLocal() as db:
            row = _row(tenant, uuid.uuid4(), 5, "purchase")
            db.add(row)
            await db.commit()

            row.qty = 99
            with pytest.raises(AppendOnlyError):
                await db.commit()
            await db.rollback()

            await db.delete(row)
            with pytest.raises(AppendOnlyError):
                await db.commit()
