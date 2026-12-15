"""HTTP only: read the request, call one service method, return its result."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from core.db import get_db
from core.pagination import CursorPage
from core.security.dependencies import CurrentUser, require_permission
from modules.orders.contracts.schemas import OrderCreate, OrderPublic, OrderUpdate
from modules.orders.permissions.definitions import CANCEL, CREATE, READ, RESOURCE, WRITE
from modules.orders.services.order_service import OrderService

router = APIRouter(prefix="/orders", tags=["orders"])

DB = Annotated[AsyncSession, Depends(get_db)]


CanRead = Annotated[CurrentUser, Depends(require_permission(RESOURCE, READ))]
CanCreate = Annotated[CurrentUser, Depends(require_permission(RESOURCE, CREATE))]
CanWrite = Annotated[CurrentUser, Depends(require_permission(RESOURCE, WRITE))]
CanCancel = Annotated[CurrentUser, Depends(require_permission(RESOURCE, CANCEL))]


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_order(data: OrderCreate, db: DB, user: CanCreate) -> OrderPublic:
    return await OrderService(db, user).create(data)


@router.get("")
async def list_orders(
    db: DB,
    user: CanRead,
    cursor: str | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> CursorPage[OrderPublic]:
    return await OrderService(db, user).list(cursor, limit)


@router.get("/{order_id}")
async def get_order(order_id: uuid.UUID, db: DB, user: CanRead) -> OrderPublic:
    return await OrderService(db, user).get(order_id)


@router.patch("/{order_id}")
async def update_order(
    order_id: uuid.UUID, data: OrderUpdate, db: DB, user: CanWrite
) -> OrderPublic:
    return await OrderService(db, user).update(order_id, data)


@router.post("/{order_id}/cancel")
async def cancel_order(order_id: uuid.UUID, db: DB, user: CanCancel) -> OrderPublic:
    return await OrderService(db, user).cancel(order_id)
