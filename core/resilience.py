"""Calls to outside services (auth service, SMS gateway, LLM API ...) fail now and then.

retry          try again a few times, waiting longer each time (with jitter)
with_timeout   never wait for ever
CircuitBreaker after N failures in a row, stop calling for a while and fail fast,
               so a dead service does not slow every request down

breaker = CircuitBreaker("sms", failure_threshold=5, reset_after=30)

@retry(attempts=3, on=(httpx.TransportError,))
async def send(...): await breaker.call(client.post, ...)
"""

import asyncio
import functools
import logging
import random
import time
from collections.abc import Awaitable, Callable
from typing import Any, ParamSpec, TypeVar

log = logging.getLogger(__name__)

P = ParamSpec("P")
R = TypeVar("R")


class CircuitOpenError(RuntimeError):
    """The service failed too often; calls are refused until it has had time to recover."""


def retry(
    attempts: int = 3,
    base_delay: float = 0.2,
    max_delay: float = 5.0,
    on: tuple[type[BaseException], ...] = (Exception,),
) -> Callable[[Callable[P, Awaitable[R]]], Callable[P, Awaitable[R]]]:
    """Retry an async function on the given errors: 0.2s, 0.4s, 0.8s ... plus jitter."""

    def decorator(func: Callable[P, Awaitable[R]]) -> Callable[P, Awaitable[R]]:
        @functools.wraps(func)
        async def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            for attempt in range(1, attempts + 1):
                try:
                    return await func(*args, **kwargs)
                except CircuitOpenError:
                    raise  # retrying an open circuit only wastes time
                except on as exc:
                    if attempt == attempts:
                        raise
                    delay = min(max_delay, base_delay * 2 ** (attempt - 1))
                    delay += random.uniform(0, delay / 2)  # jitter: not for security
                    log.warning(
                        "retrying %s after %s (attempt %d/%d)",
                        getattr(func, "__qualname__", repr(func)),
                        type(exc).__name__,
                        attempt,
                        attempts,
                    )
                    await asyncio.sleep(delay)
            raise AssertionError("unreachable")

        return wrapper

    return decorator


async def with_timeout[T](awaitable: Awaitable[T], seconds: float) -> T:
    return await asyncio.wait_for(awaitable, timeout=seconds)


class CircuitBreaker:
    """Per process. States: closed (normal) -> open (refuse) -> half-open (one trial call)."""

    def __init__(self, name: str, failure_threshold: int = 5, reset_after: float = 30.0) -> None:
        self.name = name
        self.failure_threshold = failure_threshold
        self.reset_after = reset_after
        self.failures = 0
        self.opened_at: float | None = None

    @property
    def state(self) -> str:
        if self.opened_at is None:
            return "closed"
        if time.monotonic() - self.opened_at >= self.reset_after:
            return "half-open"
        return "open"

    async def call(self, func: Callable[..., Awaitable[R]], *args: Any, **kwargs: Any) -> R:
        if self.state == "open":
            raise CircuitOpenError(f"{self.name} is unavailable; not calling it for now")
        try:
            result = await func(*args, **kwargs)
        except Exception:
            self.failures += 1
            if self.state == "half-open" or self.failures >= self.failure_threshold:
                if self.opened_at is None or self.state == "half-open":
                    log.error("circuit %s opened after %d failures", self.name, self.failures)
                self.opened_at = time.monotonic()
            raise
        self.failures = 0
        self.opened_at = None
        return result

    def reset(self) -> None:
        self.failures = 0
        self.opened_at = None
