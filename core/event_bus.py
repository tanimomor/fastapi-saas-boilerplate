"""In-process event bus.

The handler list is shared and filled once at start (each module's setup()).
The events of one request wait in its session and are published only after
the database commit succeeds, so a rolled-back change never sends an event.
"""

import logging
from collections import defaultdict
from collections.abc import Awaitable, Callable
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

log = logging.getLogger(__name__)

Handler = Callable[[Any], Awaitable[None]]
_handlers: dict[type, list[Handler]] = defaultdict(list)

_PENDING = "pending_events"


def subscribe(event_type: type, handler: Handler) -> None:
    _handlers[event_type].append(handler)


async def publish(event: object) -> None:
    for handler in _handlers.get(type(event), []):
        try:
            await handler(event)
        except Exception:
            # One failing handler must not stop the others or the request.
            log.exception("event handler failed", extra={"event": type(event).__name__})


def record(session: AsyncSession, event: object) -> None:
    """Keep an event until this session commits."""
    session.info.setdefault(_PENDING, []).append(event)


async def commit_and_publish(session: AsyncSession) -> None:
    """Commit, then publish the events recorded in this session."""
    await session.commit()
    events: list[object] = session.info.pop(_PENDING, [])
    for event in events:
        await publish(event)


def clear_handlers() -> None:
    """Used by tests."""
    _handlers.clear()
