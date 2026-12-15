"""Text -> overlapping chunks -> embeddings -> vector store."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from modules.ai.llm.client import LLMClient
from modules.ai.rag.vector_store import replace_chunks


def chunk_text(text: str, size: int = 800, overlap: int = 100) -> list[str]:
    """Split by words into chunks of about `size` characters that share `overlap`
    characters with the previous one, so a sentence cut at the edge is not lost."""
    if overlap >= size:
        raise ValueError("overlap must be smaller than size")
    words = text.split()
    chunks: list[str] = []
    current: list[str] = []
    length = 0
    for word in words:
        if current and length + len(word) + 1 > size:
            chunks.append(" ".join(current))
            tail: list[str] = []
            tail_len = 0
            for w in reversed(current):
                if tail_len + len(w) + 1 > overlap:
                    break
                tail.insert(0, w)
                tail_len += len(w) + 1
            current, length = tail, tail_len
        current.append(word)
        length += len(word) + 1
    if current:
        chunks.append(" ".join(current))
    return chunks


async def ingest(
    session: AsyncSession, llm: LLMClient, source_type: str, source_id: uuid.UUID, text: str
) -> int:
    chunks = chunk_text(text)
    if not chunks:
        return 0
    vectors = await llm.embed(chunks)
    await replace_chunks(session, source_type, source_id, chunks, vectors)
    return len(chunks)  # the caller's unit of work commits
