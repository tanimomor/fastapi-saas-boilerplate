"""Row-level rules (e.g. "only your own branch"). None yet: every row of the tenant."""

from typing import Any

from sqlalchemy import Select

from core.security.dependencies import CurrentUser


def apply(stmt: Select[Any], user: CurrentUser) -> Select[Any]:
    return stmt
