import pytest

from core.resilience import CircuitBreaker, CircuitOpenError, retry


class Flaky:
    def __init__(self, failures: int) -> None:
        self.failures = failures
        self.calls = 0

    async def __call__(self) -> str:
        self.calls += 1
        if self.calls <= self.failures:
            raise ConnectionError("down")
        return "ok"


async def test_retry_succeeds_after_temporary_failures() -> None:
    flaky = Flaky(failures=2)
    assert await retry(attempts=3, base_delay=0, on=(ConnectionError,))(flaky)() == "ok"
    assert flaky.calls == 3


async def test_retry_gives_up_and_raises() -> None:
    flaky = Flaky(failures=5)
    with pytest.raises(ConnectionError):
        await retry(attempts=3, base_delay=0, on=(ConnectionError,))(flaky)()
    assert flaky.calls == 3


async def test_retry_ignores_other_errors() -> None:
    async def broken() -> None:
        raise ValueError("bug")

    with pytest.raises(ValueError, match="bug"):
        await retry(attempts=3, base_delay=0, on=(ConnectionError,))(broken)()


async def test_circuit_opens_then_recovers() -> None:
    breaker = CircuitBreaker("test", failure_threshold=2, reset_after=0.05)
    flaky = Flaky(failures=2)
    for _ in range(2):
        with pytest.raises(ConnectionError):
            await breaker.call(flaky)
    assert breaker.state == "open"
    with pytest.raises(CircuitOpenError):
        await breaker.call(flaky)
    assert flaky.calls == 2  # the open circuit did not call the service

    import asyncio

    await asyncio.sleep(0.06)
    assert breaker.state == "half-open"
    assert await breaker.call(flaky) == "ok"
    assert breaker.state == "closed"
