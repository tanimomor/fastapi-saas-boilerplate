"""Alembic: loads every installed module so all its tables are known, then
compares them with the database.

    alembic revision --autogenerate -m "add invoices"
    alembic upgrade head
"""

import asyncio
import importlib
from logging.config import fileConfig
from typing import Any, Literal

from alembic import context
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import create_async_engine

from core.base.helpers import MoneyType
from core.base.model import Base
from core.config import settings
from core.modules import load_modules

config = context.config
if config.config_file_name:
    fileConfig(config.config_file_name)

# core's own tables, then every installed module's tables
for name in ("core.documents.numbering", "core.features.store"):
    importlib.import_module(name)
load_modules()
target_metadata = Base.metadata


def render_item(type_: str, obj: Any, autogen_context: Any) -> str | Literal[False]:
    """Our own column types are written as plain SQL types in migration files."""
    if type_ == "type" and isinstance(obj, MoneyType):
        return "sa.BigInteger()"
    return False


def run_offline() -> None:
    context.configure(
        url=settings.database_url, target_metadata=target_metadata, render_item=render_item
    )
    with context.begin_transaction():
        context.run_migrations()


def _run(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
        render_item=render_item,
    )
    with context.begin_transaction():
        context.run_migrations()


async def run_online() -> None:
    engine = create_async_engine(settings.database_url)
    async with engine.connect() as connection:
        await connection.run_sync(_run)
    await engine.dispose()


if context.is_offline_mode():
    run_offline()
else:
    asyncio.run(run_online())
