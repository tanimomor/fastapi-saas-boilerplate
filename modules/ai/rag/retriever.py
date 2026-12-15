"""Find the chunks closest to a question. Add a re-ranker here later
(a cross-encoder model) if the plain vector order is not good enough."""

import uuid
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from modules.ai.llm.client import LLMClient
from modules.ai.rag.vector_store import search


@dataclass(frozen=True)
class Retrieved:
    content: str
    source_type: str
    source_id: uuid.UUID
    score: float  # 1 = same meaning, 0 = unrelated


async def retrieve(
    session: AsyncSession, llm: LLMClient, query: str, k: int = 5
) -> list[Retrieved]:
    [vector] = await llm.embed([query])
    hits = await search(session, vector, k)
    return [
        Retrieved(e.content, e.source_type, e.source_id, round(1 - distance, 4))
        for e, distance in hits
    ]
