"""@router.post("/chat", dependencies=[Depends(require_feature("ai_assistant"))])"""

from collections.abc import Awaitable, Callable
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from core.db import get_db
from core.exceptions import ForbiddenError
from core.features.store import is_enabled
from core.security.dependencies import CurrentUser, CurrentUserDep


def require_feature(key: str) -> Callable[..., Awaitable[CurrentUser]]:
    async def checker(
        user: CurrentUserDep, session: Annotated[AsyncSession, Depends(get_db)]
    ) -> CurrentUser:
        if not await is_enabled(session, user.tenant_id, user.plan, key):
            raise ForbiddenError("feature_disabled", feature=key)
        return user

    return checker
