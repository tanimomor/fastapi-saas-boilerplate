"""Heavy AI work runs on its own Celery queue ("ai"), so it never delays the
ordinary jobs:  celery -A core.celery_app worker -Q ai"""

import asyncio
import uuid

from core.celery_app import celery
from core.db import SessionLocal
from core.tenancy.context import tenant_scope
from modules.ai.llm.client import get_llm
from modules.ai.rag.ingest import ingest


@celery.task(name="ai.embed_document")
def embed_document(tenant_id: str, source_type: str, source_id: str, text: str) -> int:
    return asyncio.run(_embed(uuid.UUID(tenant_id), source_type, uuid.UUID(source_id), text))


async def _embed(tenant_id: uuid.UUID, source_type: str, source_id: uuid.UUID, text: str) -> int:
    with tenant_scope(tenant_id):
        async with SessionLocal() as session:
            return await ingest(session, get_llm(), source_type, source_id, text)
