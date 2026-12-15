"""One engine (connection pool) per process; one session per request."""

from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from core.config import settings
from core.tenancy.filters import install_tenant_filter

engine = (
    # Tests run each case on its own event loop, so connections are not pooled there.
    create_async_engine(settings.database_url, poolclass=NullPool)
    if settings.is_test
    else create_async_engine(
        settings.database_url, pool_size=settings.db_pool_size, pool_pre_ping=True
    )
)

SessionLocal = async_sessionmaker(engine, expire_on_commit=False)

install_tenant_filter()


async def get_db() -> AsyncIterator[AsyncSession]:
    """FastAPI dependency: a new session for each request, closed at the end."""
    async with SessionLocal() as session:
        yield session
