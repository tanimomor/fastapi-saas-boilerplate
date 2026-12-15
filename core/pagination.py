"""Cursor (keyset) pagination by default; offset only for small admin lists.

Ids are UUIDv7, which grow with time, so "newest first" is ORDER BY id DESC and
the next page is everything older than the last id seen. The cost stays the same
on page 1 and on page 10,000.
"""

import base64
import uuid
from typing import Any

from pydantic import BaseModel, Field
from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from core.exceptions import BadRequestError

MAX_LIMIT = 100


class CursorPage[T](BaseModel):
    items: list[T]
    next_cursor: str | None = Field(description="Pass as ?cursor= for the next page; null at end")


class OffsetPage[T](BaseModel):
    items: list[T]
    total: int
    page: int
    size: int


def encode_cursor(last_id: uuid.UUID) -> str:
    return base64.urlsafe_b64encode(last_id.bytes).decode().rstrip("=")


def decode_cursor(cursor: str) -> uuid.UUID:
    try:
        return uuid.UUID(bytes=base64.urlsafe_b64decode(cursor + "=" * (-len(cursor) % 4)))
    except ValueError as exc:
        raise BadRequestError("invalid_cursor") from exc


async def paginate_cursor(
    session: AsyncSession, stmt: Select[Any], id_column: Any, cursor: str | None, limit: int
) -> tuple[list[Any], str | None]:
    """Rows of `stmt` newest first, and the cursor of the next page."""
    limit = max(1, min(limit, MAX_LIMIT))
    if cursor:
        stmt = stmt.where(id_column < decode_cursor(cursor))
    rows = list((await session.scalars(stmt.order_by(id_column.desc()).limit(limit + 1))).all())
    has_more = len(rows) > limit
    rows = rows[:limit]
    return rows, encode_cursor(rows[-1].id) if has_more else None


async def paginate_offset(
    session: AsyncSession, stmt: Select[Any], page: int, size: int
) -> tuple[list[Any], int]:
    size = max(1, min(size, MAX_LIMIT))
    page = max(1, page)
    total = (await session.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()
    rows = list((await session.scalars(stmt.offset((page - 1) * size).limit(size))).all())
    return rows, total
