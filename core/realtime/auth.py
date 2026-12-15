"""A socket connects with the same token as the API:
    io(url, { auth: { token } })
The user's tenant is remembered for the life of the connection."""

from typing import Any

from core.exceptions import AppError
from core.realtime.channels import room_name
from core.realtime.server import sio
from core.security.jwt import decode_token


@sio.event
async def connect(sid: str, environ: dict[str, Any], auth: dict[str, Any] | None) -> bool:
    token = (auth or {}).get("token")
    if not token:
        return False
    try:
        claims = decode_token(token)
    except AppError:
        return False
    await sio.save_session(sid, {"user_id": claims["sub"], "tenant_id": str(claims["tid"])})
    await sio.enter_room(sid, room_name(str(claims["tid"]), f"user:{claims['sub']}"))
    return True
