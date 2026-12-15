"""Loads the modules named in settings.installed_modules, and lets modules
offer each other services through their contracts without importing each other.

Each modules/<name>/module.py has:
    name: str
    router: fastapi.APIRouter | None
    def setup() -> None      # subscribe handlers, load messages, register permissions ...
"""

import importlib
from collections.abc import Callable
from types import ModuleType
from typing import Any

from core.config import settings

_providers: dict[type, Callable[..., Any]] = {}
_loaded: list[ModuleType] = []


def load_modules() -> list[ModuleType]:
    """Import every installed module and run its setup() once."""
    if _loaded:
        return _loaded
    for name in settings.installed_modules:
        module = importlib.import_module(f"modules.{name}.module")
        module.setup()
        _loaded.append(module)
    return _loaded


def provide[P](contract: type[P], factory: Callable[..., P]) -> None:
    """A module offers an implementation of one of its contracts (a Protocol)."""
    _providers[contract] = factory


def resolve[P](contract: type[P]) -> Callable[..., P]:
    """Another module gets that implementation's factory, knowing only the contract."""
    try:
        return _providers[contract]
    except KeyError as exc:
        raise LookupError(f"No module provides {contract.__name__}; is it installed?") from exc
