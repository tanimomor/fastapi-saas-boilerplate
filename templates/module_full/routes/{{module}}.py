import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from core.db import get_db
from core.pagination import CursorPage
from core.security.dependencies import CurrentUser, require_permission
from modules.{{module}}.contracts.schemas import {{Entity}}Create, {{Entity}}Public, {{Entity}}Update
from modules.{{module}}.permissions.definitions import CREATE, READ, RESOURCE, WRITE
from modules.{{module}}.services.{{entity}}_service import {{Entity}}Service

router = APIRouter(prefix="/{{module}}", tags=["{{module}}"])

DB = Annotated[AsyncSession, Depends(get_db)]
CanRead = Annotated[CurrentUser, Depends(require_permission(RESOURCE, READ))]
CanCreate = Annotated[CurrentUser, Depends(require_permission(RESOURCE, CREATE))]
CanWrite = Annotated[CurrentUser, Depends(require_permission(RESOURCE, WRITE))]


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_{{entity}}(data: {{Entity}}Create, db: DB, user: CanCreate) -> {{Entity}}Public:
    return await {{Entity}}Service(db).create(data)


@router.get("")
async def list_{{module}}(
    db: DB,
    user: CanRead,
    cursor: str | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> CursorPage[{{Entity}}Public]:
    return await {{Entity}}Service(db).list(cursor, limit)


@router.get("/{id_}")
async def get_{{entity}}(id_: uuid.UUID, db: DB, user: CanRead) -> {{Entity}}Public:
    return await {{Entity}}Service(db).get(id_)


@router.patch("/{id_}")
async def update_{{entity}}(
    id_: uuid.UUID, data: {{Entity}}Update, db: DB, user: CanWrite
) -> {{Entity}}Public:
    return await {{Entity}}Service(db).update(id_, data)


@router.post("/{id_}/archive")
async def archive_{{entity}}(id_: uuid.UUID, db: DB, user: CanWrite) -> {{Entity}}Public:
    return await {{Entity}}Service(db).archive(id_)
