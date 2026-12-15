"""A tenant's own feature switches, which win over the plan's defaults.
Kept in the database, cached in Redis."""

import json
import logging
import uuid

from sqlalchemy import String, UniqueConstraint, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from core.base.model import BaseEntity
from core.features.flags import default_for, get_feature
from core.redis import get_redis

log = logging.getLogger(__name__)

CACHE_SECONDS = 300


class FeatureOverride(BaseEntity):
    __tablename__ = "feature_overrides"
    __table_args__ = (UniqueConstraint("tenant_id", "feature"),)

    feature: Mapped[str] = mapped_column(String(80))
    enabled: Mapped[bool]


def _key(tenant_id: uuid.UUID) -> str:
    return f"features:{tenant_id}"


async def overrides_of(session: AsyncSession, tenant_id: uuid.UUID) -> dict[str, bool]:
    redis = get_redis()
    try:
        cached = await redis.get(_key(tenant_id))
        if cached is not None:
            result: dict[str, bool] = json.loads(cached)
            return result
    except Exception:
        log.warning("feature cache unavailable")
    rows = await session.scalars(
        select(FeatureOverride).where(FeatureOverride.tenant_id == tenant_id)
    )
    overrides = {row.feature: row.enabled for row in rows}
    try:
        await redis.set(_key(tenant_id), json.dumps(overrides), ex=CACHE_SECONDS)
    except Exception:
        log.warning("could not cache features")
    return overrides


async def is_enabled(session: AsyncSession, tenant_id: uuid.UUID, plan: str, key: str) -> bool:
    get_feature(key)  # unknown keys are a bug, not "off"
    overrides = await overrides_of(session, tenant_id)
    if key in overrides:
        return overrides[key]
    return default_for(key, plan)


async def set_override(
    session: AsyncSession, tenant_id: uuid.UUID, key: str, *, enabled: bool | None
) -> None:
    """enabled=None removes the override, so the plan decides again."""
    get_feature(key)
    row = await session.scalar(
        select(FeatureOverride).where(
            FeatureOverride.tenant_id == tenant_id, FeatureOverride.feature == key
        )
    )
    if enabled is None:
        if row is not None:
            await session.delete(row)
    elif row is None:
        session.add(FeatureOverride(tenant_id=tenant_id, feature=key, enabled=enabled))
    else:
        row.enabled = enabled
    await session.commit()
    await get_redis().delete(_key(tenant_id))
