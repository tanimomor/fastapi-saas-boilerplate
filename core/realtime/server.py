"""One Socket.IO endpoint (/socket.io) for every module.

With Redis, an event emitted by one worker reaches clients connected to any worker.
"""

from typing import Any

import socketio

from core.config import settings

_manager = (
    socketio.AsyncRedisManager(settings.redis_url)
    if settings.realtime_use_redis and not settings.is_test
    else None
)

sio = socketio.AsyncServer(
    async_mode="asgi",
    client_manager=_manager,
    cors_allowed_origins=settings.cors_origins or [],
)


def with_socketio(app: Any) -> Any:
    """Wraps the FastAPI app: /socket.io goes to Socket.IO, the rest to FastAPI."""
    return socketio.ASGIApp(sio, other_asgi_app=app, socketio_path="socket.io")
