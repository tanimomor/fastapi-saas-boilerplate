"""One Redis client (with its own pool) for cache, rate limits and idempotency."""

from redis.asyncio import Redis

from core.config import settings

_client: Redis = Redis.from_url(settings.redis_url, decode_responses=True)


def get_redis() -> Redis:
    return _client


def set_redis(client: Redis) -> None:
    """Used by tests to swap in a fake Redis."""
    global _client
    _client = client


async def close_redis() -> None:
    await _client.aclose()
