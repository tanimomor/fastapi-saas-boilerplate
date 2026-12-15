"""Document numbers per tenant, prefix and year: ORD-2026-00001, ORD-2026-00002 ...
(like Frappe's naming series).

The counter row is locked (SELECT ... FOR UPDATE) until the transaction ends,
so two requests at the same moment never get the same number.
"""

from datetime import date

from sqlalchemy import String, UniqueConstraint, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from core.base.model import BaseEntity, new_id
from core.tenancy.context import require_tenant


class NumberSeries(BaseEntity):
    __tablename__ = "number_series"
    __table_args__ = (UniqueConstraint("tenant_id", "series"),)

    series: Mapped[str] = mapped_column(String(40))  # "ORD-2026"
    current: Mapped[int] = mapped_column(default=0)


async def next_number(session: AsyncSession, prefix: str, on: date | None = None) -> str:
    """Call inside the transaction that saves the document."""
    tenant_id = require_tenant()
    series = f"{prefix}-{(on or date.today()).year}"
    await session.execute(
        insert(NumberSeries)
        .values(id=new_id(), tenant_id=tenant_id, series=series, current=0, extra={})
        .on_conflict_do_nothing(index_elements=["tenant_id", "series"])
    )
    row = await session.scalar(
        select(NumberSeries).where(NumberSeries.series == series).with_for_update()
    )
    assert row is not None
    row.current += 1
    return f"{series}-{row.current:05d}"
