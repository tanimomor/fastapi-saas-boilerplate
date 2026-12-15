"""The only place that queries the database. Services use repositories."""

import uuid
from typing import Any, ClassVar

from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession

from core.base.model import BaseEntity
from core.pagination import paginate_cursor


class BaseRepository[ModelT: BaseEntity]:
    model: ClassVar[type[Any]]

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    def query(self) -> Select[tuple[ModelT]]:
        """The base SELECT. The tenant filter is added on its own."""
        return select(self.model)

    async def get(self, id_: uuid.UUID) -> ModelT | None:
        result: ModelT | None = await self.session.scalar(self.query().where(self.model.id == id_))
        return result

    async def list_page(
        self, cursor: str | None, limit: int, stmt: Select[tuple[ModelT]] | None = None
    ) -> tuple[list[ModelT], str | None]:
        return await paginate_cursor(
            self.session, stmt if stmt is not None else self.query(), self.model.id, cursor, limit
        )

    def add(self, entity: ModelT) -> ModelT:
        self.session.add(entity)
        return entity

    async def delete(self, entity: ModelT) -> None:
        await self.session.delete(entity)
