import logging
from typing import Protocol

import httpx

from core.config import settings

log = logging.getLogger(__name__)


class SmsSender(Protocol):
    async def send(self, to: str, text: str) -> None: ...


class ConsoleSms:
    async def send(self, to: str, text: str) -> None:
        log.info("sms to %s: %s", to, text)


class HttpSms:
    """A generic HTTP gateway. Change the payload to your provider's format."""

    async def send(self, to: str, text: str) -> None:
        assert settings.sms_api_url
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.post(
                settings.sms_api_url,
                json={"to": to, "message": text},
                headers={"Authorization": f"Bearer {settings.sms_api_key}"},
            )
            response.raise_for_status()


def get_sms() -> SmsSender:
    return HttpSms() if settings.sms_api_url else ConsoleSms()
