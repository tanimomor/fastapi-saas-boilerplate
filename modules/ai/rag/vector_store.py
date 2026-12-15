"""Embeddings in PostgreSQL with pgvector, filtered by tenant like every table,
so one shop's documents never come up in another shop's search.
Needs `CREATE EXTENSION vector;` (the docker-compose database has it)."""

import uuid

from pgvector.sqlalchemy import Vector
from sqlalchemy import String, Text, delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from core.base.model import BaseEntity
from core.config import settings
from core.tenancy.context import require_tenant


class Embedding(BaseEntity):
    __tablename__ = "ai_embeddings"
    __table_args__ = {"info": {"requires_extension": "vector"}}

    source_type: Mapped[str] = mapped_column(String(40), index=True)  # "product", "doc" ...
    source_id: Mapped[uuid.UUID] = mapped_column(index=True)
    chunk_index: Mapped[int]
    content: Mapped[str] = mapped_column(Text)
    embedding: Mapped[list[float]] = mapped_column(Vector(settings.embedding_dimensions))


async def replace_chunks(
    session: AsyncSession,
    source_type: str,
    source_id: uuid.UUID,
    chunks: list[str],
    vectors: list[list[float]],
) -> None:
    tenant_id = require_tenant()
    await session.execute(
        delete(Embedding).where(
            Embedding.tenant_id == tenant_id,
            Embedding.source_type == source_type,
            Embedding.source_id == source_id,
        )
    )
    session.add_all(
        Embedding(
            tenant_id=tenant_id,
            source_type=source_type,
            source_id=source_id,
            chunk_index=i,
            content=chunk,
            embedding=vector,
        )
        for i, (chunk, vector) in enumerate(zip(chunks, vectors, strict=True))
    )


async def search(
    session: AsyncSession, vector: list[float], k: int = 5
) -> list[tuple[Embedding, float]]:
    distance = Embedding.embedding.cosine_distance(vector)
    rows = await session.execute(select(Embedding, distance).order_by(distance).limit(k))
    return [(row[0], float(row[1])) for row in rows.all()]
