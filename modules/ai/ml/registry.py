"""Model versions, kept in file storage (local disk, S3 ...):
models/<name>/v1.json, v2.json ... and latest.json pointing at the newest."""

import json
from typing import Any

from core.integrations.storage import Storage


async def save_model(storage: Storage, name: str, model: dict[str, Any]) -> int:
    version = await latest_version(storage, name) + 1
    await storage.save(f"models/{name}/v{version}.json", json.dumps(model).encode())
    await storage.save(f"models/{name}/latest.json", json.dumps({"version": version}).encode())
    return version


async def latest_version(storage: Storage, name: str) -> int:
    key = f"models/{name}/latest.json"
    if not await storage.exists(key):
        return 0
    return int(json.loads(await storage.read(key))["version"])


async def load_model(storage: Storage, name: str, version: int | None = None) -> dict[str, Any]:
    version = version or await latest_version(storage, name)
    if version == 0:
        raise LookupError(f"no saved model named {name}")
    model: dict[str, Any] = json.loads(await storage.read(f"models/{name}/v{version}.json"))
    return model
