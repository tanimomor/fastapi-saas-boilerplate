import uuid
from dataclasses import dataclass

import pytest
from sqlalchemy import select

from core import event_bus
from core.documents.numbering import NumberSeries
from core.tenancy.context import get_tenant
from core.unit_of_work import UnitOfWork


@dataclass(frozen=True)
class Happened:
    series: str


published: list[Happened] = []


async def _remember(event: Happened) -> None:
    published.append(event)


event_bus.subscribe(Happened, _remember)


def _row(tenant: uuid.UUID, series: str) -> NumberSeries:
    return NumberSeries(tenant_id=tenant, series=series, current=0)


async def test_commits_and_publishes_after_the_block() -> None:
    tenant, series = uuid.uuid4(), f"T-{uuid.uuid4().hex[:8]}"
    async with UnitOfWork(tenant) as uow:
        assert get_tenant() == tenant
        uow.session.add(_row(tenant, series))
        uow.record(Happened(series))
        assert Happened(series) not in published  # not before the commit
    assert get_tenant() is None
    assert Happened(series) in published

    async with UnitOfWork(tenant) as uow:
        saved = await uow.session.scalar(select(NumberSeries).where(NumberSeries.series == series))
        assert saved is not None


async def test_an_error_rolls_back_and_publishes_nothing() -> None:
    tenant, series = uuid.uuid4(), f"T-{uuid.uuid4().hex[:8]}"

    async def failing_job() -> None:
        async with UnitOfWork(tenant) as uow:
            uow.session.add(_row(tenant, series))
            await uow.session.flush()
            uow.record(Happened(series))
            raise RuntimeError("boom")

    with pytest.raises(RuntimeError, match="boom"):
        await failing_job()
    assert Happened(series) not in published
    async with UnitOfWork(tenant) as uow:
        found = await uow.session.scalar(select(NumberSeries).where(NumberSeries.series == series))
        assert found is None
