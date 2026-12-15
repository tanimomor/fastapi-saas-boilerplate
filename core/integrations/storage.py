"""Files (pictures, PDFs, ML model artifacts). Local disk in development;
add an S3/R2 implementation of the same Protocol for production."""

import asyncio
from pathlib import Path
from typing import Protocol

from core.config import settings


class Storage(Protocol):
    async def save(self, key: str, data: bytes) -> str: ...
    async def read(self, key: str) -> bytes: ...
    async def exists(self, key: str) -> bool: ...


class LocalStorage:
    def __init__(self, root: str | None = None) -> None:
        self.root = Path(root or settings.storage_dir)

    def _path(self, key: str) -> Path:
        path = (self.root / key).resolve()
        if self.root.resolve() not in path.parents:
            raise ValueError("key escapes the storage folder")
        return path

    async def save(self, key: str, data: bytes) -> str:
        path = self._path(key)
        await asyncio.to_thread(path.parent.mkdir, parents=True, exist_ok=True)
        await asyncio.to_thread(path.write_bytes, data)
        return key

    async def read(self, key: str) -> bytes:
        return await asyncio.to_thread(self._path(key).read_bytes)

    async def exists(self, key: str) -> bool:
        return await asyncio.to_thread(self._path(key).exists)


def get_storage() -> Storage:
    return LocalStorage()
