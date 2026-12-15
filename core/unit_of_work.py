"""Unit of Work for code that runs outside a request: Celery tasks, scripts, consumers.

All changes inside the block are saved together, or none are. Events recorded in the
block are published only after the commit succeeds.

    async with UnitOfWork(tenant_id) as uow:
        order = await uow.session.get(Order, order_id)
        order.cancel()
        uow.record(OrderCancelled(order.tenant_id, order.id))
    # committed and published here; on an exception: rolled back, nothing published

Inside a request you do not need this: the request's session (core.db.get_db) is the
unit of work, and the service ends it with commit_and_publish(). Either way, only the
outermost use case commits; code called through another module's contract never does.
"""

import uuid
from contextvars import Token
from types import TracebackType
from typing import Self

from sqlalchemy.ext.asyncio import AsyncSession

from core import event_bus
from core.db import SessionLocal
from core.tenancy.context import pop_tenant, push_tenant


class UnitOfWork:
    def __init__(self, tenant_id: uuid.UUID | None = None) -> None:
        """With a tenant id, the block runs as that tenant (queries are filtered).
        Without one, it sees every tenant, e.g. for a nightly job."""
        self.tenant_id = tenant_id
        self._tenant_token: Token[uuid.UUID | None] | None = None
        self._session: AsyncSession | None = None

    @property
    def session(self) -> AsyncSession:
        if self._session is None:
            raise RuntimeError("use UnitOfWork inside `async with`")
        return self._session

    async def __aenter__(self) -> Self:
        self._tenant_token = push_tenant(self.tenant_id)
        self._session = SessionLocal()
        return self

    def record(self, event: object) -> None:
        event_bus.record(self.session, event)

    async def commit(self) -> None:
        """Commit early (e.g. in batches); the block commits again at the end."""
        await event_bus.commit_and_publish(self.session)

    async def rollback(self) -> None:
        self.session.info.pop("pending_events", None)
        await self.session.rollback()

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        try:
            if exc_type is None:
                await self.commit()
            else:
                await self.rollback()
        finally:
            await self.session.close()
            self._session = None
            if self._tenant_token is not None:
                pop_tenant(self._tenant_token)
