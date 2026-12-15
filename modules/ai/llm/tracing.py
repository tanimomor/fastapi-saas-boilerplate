"""LLM tracing with Langfuse: each call's prompt, answer, tokens, cost and time.
Does nothing unless the Langfuse keys are set and `uv sync --extra ai` installed it."""

from collections.abc import Callable
from typing import Any, TypeVar

from core.config import settings

F = TypeVar("F", bound=Callable[..., Any])


def traced(name: str) -> Callable[[F], F]:
    if not (settings.langfuse_public_key and settings.langfuse_secret_key):
        return lambda func: func
    try:
        from langfuse import observe
    except ImportError:
        return lambda func: func
    decorator: Callable[[F], F] = observe(name=name)
    return decorator
