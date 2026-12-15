"""Every SELECT on a tenant's table gets WHERE tenant_id = <current tenant>,
without anyone writing it. One forgotten filter would show one shop's data to another.

Jobs that must see all tenants run without a tenant set, or pass
execution_options(skip_tenant_filter=True).
"""

from typing import Any

from sqlalchemy import event
from sqlalchemy.orm import ORMExecuteState, Session, with_loader_criteria

from core.tenancy.context import get_tenant

_installed = False


def install_tenant_filter() -> None:
    global _installed
    if _installed:
        return
    _installed = True
    event.listen(Session, "do_orm_execute", _add_tenant_criteria)
    event.listen(Session, "before_flush", _fill_tenant_id)


def _add_tenant_criteria(state: ORMExecuteState) -> None:
    from core.base.model import BaseEntity

    if (
        not state.is_select
        or state.is_column_load
        or state.is_relationship_load
        or state.execution_options.get("skip_tenant_filter", False)
    ):
        return
    tenant_id = get_tenant()
    if tenant_id is None:
        return
    state.statement = state.statement.options(
        with_loader_criteria(
            BaseEntity,
            lambda cls: cls.tenant_id == tenant_id,
            include_aliases=True,
        )
    )


def _fill_tenant_id(session: Session, flush_context: Any, instances: Any) -> None:
    """New rows get the current tenant if the code did not set one."""
    from core.base.model import BaseEntity

    tenant_id = get_tenant()
    if tenant_id is None:
        return
    for obj in session.new:
        if isinstance(obj, BaseEntity) and obj.tenant_id is None:
            obj.tenant_id = tenant_id
