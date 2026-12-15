"""Queries every document table needs: by number, by status, with its lines."""

from typing import Any

from sqlalchemy import Select
from sqlalchemy.orm import selectinload

from core.base.model import BaseEntity
from core.base.repository import BaseRepository


class DocumentRepository[DocT: BaseEntity](BaseRepository[DocT]):
    lines_attr: str = "lines"

    def with_lines(self) -> Select[tuple[DocT]]:
        return self.query().options(selectinload(getattr(self.model, self.lines_attr)))

    async def get_with_lines(self, id_: Any) -> DocT | None:
        result: DocT | None = await self.session.scalar(
            self.with_lines().where(self.model.id == id_)
        )
        return result

    async def get_by_number(self, number: str) -> DocT | None:
        result: DocT | None = await self.session.scalar(
            self.with_lines().where(self.model.number == number)
        )
        return result

    def by_status(self, status: str) -> Select[tuple[DocT]]:
        return self.with_lines().where(self.model.status == status)
