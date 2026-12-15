"""Row-level rules the auth service cannot check, because it does not have the rows:
without Order:read_all, a user sees only the orders they created ("if owner")."""

from typing import Any

from sqlalchemy import Select

from core.security.dependencies import CurrentUser
from modules.orders.domain.models import Order
from modules.orders.permissions.definitions import READ_ALL, RESOURCE


def apply(stmt: Select[Any], user: CurrentUser) -> Select[Any]:
    if user.can(RESOURCE, READ_ALL):
        return stmt
    return stmt.where(Order.created_by == user.id)
