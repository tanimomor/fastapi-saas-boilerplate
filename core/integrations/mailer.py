import asyncio
import logging
import smtplib
from email.message import EmailMessage
from typing import Protocol

from core.config import settings

log = logging.getLogger(__name__)


class Mailer(Protocol):
    async def send(self, to: str, subject: str, body: str) -> None: ...


class ConsoleMailer:
    """Local development: writes the email to the log instead of sending it."""

    async def send(self, to: str, subject: str, body: str) -> None:
        log.info("email to %s: %s\n%s", to, subject, body)


class SmtpMailer:
    async def send(self, to: str, subject: str, body: str) -> None:
        message = EmailMessage()
        message["From"] = settings.mail_from
        message["To"] = to
        message["Subject"] = subject
        message.set_content(body)
        await asyncio.to_thread(self._send, message)

    def _send(self, message: EmailMessage) -> None:
        assert settings.smtp_host
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as smtp:
            smtp.starttls()
            if settings.smtp_user and settings.smtp_password:
                smtp.login(settings.smtp_user, settings.smtp_password)
            smtp.send_message(message)


def get_mailer() -> Mailer:
    return SmtpMailer() if settings.smtp_host else ConsoleMailer()
