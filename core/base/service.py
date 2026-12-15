"""Ready-made create / get / list / update. A module's service extends it and
overrides only what has its own rules."""

import uuid
from typing import Any, ClassVar

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from core.base.model import BaseEntity
from core.base.repository import BaseRepository
from core.event_bus import commit_and_publish, record
from core.exceptions import NotFoundError
from core.pagination import CursorPage
from core.tenancy.context import require_tenant


class CrudService[ModelT: BaseEntity, CreateT: BaseModel, UpdateT: BaseModel, PublicT: BaseModel]:
    repository_class: ClassVar[type[BaseRepository[Any]]]
    public_schema: ClassVar[type[BaseModel]]
    not_found_code: ClassVar[str] = "not_found"

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repo: BaseRepository[ModelT] = self.repository_class(session)

    def to_public(self, entity: ModelT) -> PublicT:
        result: PublicT = self.public_schema.model_validate(entity)  # type: ignore[assignment]
        return result

    async def get_entity(self, id_: uuid.UUID) -> ModelT:
        entity = await self.repo.get(id_)
        if entity is None:
            raise NotFoundError(self.not_found_code)
        return entity

    async def get(self, id_: uuid.UUID) -> PublicT:
        return self.to_public(await self.get_entity(id_))

    async def list(self, cursor: str | None, limit: int) -> CursorPage[PublicT]:
        rows, next_cursor = await self.repo.list_page(cursor, limit)
        return CursorPage[PublicT](items=[self.to_public(r) for r in rows], next_cursor=next_cursor)

    def created_event(self, entity: ModelT) -> object | None:
        """Override to publish an event (after commit) when a row is created."""
        return None

    async def create(self, data: CreateT) -> PublicT:
        entity = self.repository_class.model(**data.model_dump(), tenant_id=require_tenant())
        self.repo.add(entity)
        await self.session.flush()
        event = self.created_event(entity)
        if event is not None:
            record(self.session, event)
        await commit_and_publish(self.session)
        await self.session.refresh(entity)
        return self.to_public(entity)

    async def update(self, id_: uuid.UUID, data: UpdateT) -> PublicT:
        entity = await self.get_entity(id_)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(entity, field, value)
        await commit_and_publish(self.session)
        await self.session.refresh(entity)
        return self.to_public(entity)
