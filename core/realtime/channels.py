"""Channels and the bridge from domain events to sockets.

Room names always start with the tenant id, so a client can never join another
tenant's channel, whatever name it asks for.

A module says which events go where (modules/<name>/realtime.py):
    forward(OrderCreated, "order.created", channel=lambda e: "orders")
"""

from collections.abc import Callable
from typing import Any

from core import event_bus
from core.realtime.server import sio


def room_name(tenant_id: str, channel: str) -> str:
    return f"{tenant_id}:{channel}"


@sio.event
async def join(sid: str, data: dict[str, Any]) -> dict[str, Any]:
    session = await sio.get_session(sid)
    channel = str(data.get("channel", ""))
    if not channel or channel.startswith("user:"):
        return {"ok": False}
    await sio.enter_room(sid, room_name(session["tenant_id"], channel))
    return {"ok": True}


@sio.event
async def leave(sid: str, data: dict[str, Any]) -> None:
    session = await sio.get_session(sid)
    await sio.leave_room(sid, room_name(session["tenant_id"], str(data.get("channel", ""))))


def forward(
    event_type: type,
    name: str,
    channel: Callable[[Any], str],
    payload: Callable[[Any], dict[str, Any]] | None = None,
) -> None:
    """When `event_type` is published, emit `name` to the tenant's `channel` room."""

    async def emit(event: Any) -> None:
        data = payload(event) if payload else _default_payload(event)
        await sio.emit(name, data, room=room_name(str(event.tenant_id), channel(event)))

    event_bus.subscribe(event_type, emit)


def _default_payload(event: Any) -> dict[str, Any]:
    return {k: str(v) for k, v in vars(event).items()}
