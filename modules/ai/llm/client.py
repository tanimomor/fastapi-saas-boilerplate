"""One interface for any LLM provider. The default speaks the OpenAI-compatible
HTTP API, which OpenAI, Azure, Groq, vLLM, Ollama and others offer; another
provider is one more class with the same two methods."""

import json
from dataclasses import dataclass, field
from typing import Any, Protocol

import httpx

from core.config import settings
from core.resilience import CircuitBreaker, retry
from modules.ai.llm.tracing import traced

Message = dict[str, Any]

RETRY_STATUS = {408, 429, 500, 502, 503, 504}


class RetryableLLMError(RuntimeError):
    """Rate limited or a temporary server error; worth another try."""


@dataclass(frozen=True)
class ToolCall:
    id: str
    name: str
    arguments: dict[str, Any]


@dataclass(frozen=True)
class ChatResult:
    content: str | None
    tool_calls: list[ToolCall] = field(default_factory=list)


class LLMClient(Protocol):
    async def chat(
        self, messages: list[Message], tools: list[dict[str, Any]] | None = None
    ) -> ChatResult: ...

    async def embed(self, texts: list[str]) -> list[list[float]]: ...


class OpenAICompatibleClient:
    def __init__(self, base_url: str, api_key: str, model: str, embedding_model: str) -> None:
        self.model = model
        self.embedding_model = embedding_model
        self.http = httpx.AsyncClient(
            base_url=base_url, headers={"Authorization": f"Bearer {api_key}"}, timeout=60
        )
        self.breaker = CircuitBreaker("llm", failure_threshold=5, reset_after=30)

    @retry(attempts=3, base_delay=1.0, on=(httpx.TransportError, RetryableLLMError))
    async def _post(self, path: str, body: dict[str, Any]) -> dict[str, Any]:
        async def send() -> dict[str, Any]:
            response = await self.http.post(path, json=body)
            if response.status_code in RETRY_STATUS:
                raise RetryableLLMError(f"LLM API answered {response.status_code}")
            response.raise_for_status()
            data: dict[str, Any] = response.json()
            return data

        return await self.breaker.call(send)

    @traced("llm.chat")
    async def chat(
        self, messages: list[Message], tools: list[dict[str, Any]] | None = None
    ) -> ChatResult:
        body: dict[str, Any] = {"model": self.model, "messages": messages}
        if tools:
            body["tools"] = tools
        message = (await self._post("/chat/completions", body))["choices"][0]["message"]
        calls = [
            ToolCall(
                id=c["id"],
                name=c["function"]["name"],
                arguments=json.loads(c["function"].get("arguments") or "{}"),
            )
            for c in message.get("tool_calls") or []
        ]
        return ChatResult(content=message.get("content"), tool_calls=calls)

    @traced("llm.embed")
    async def embed(self, texts: list[str]) -> list[list[float]]:
        data = await self._post("/embeddings", {"model": self.embedding_model, "input": texts})
        return [item["embedding"] for item in data["data"]]


_client: LLMClient | None = None


def get_llm() -> LLMClient:
    """FastAPI dependency, and the way jobs get the client."""
    global _client
    if _client is None:
        _client = OpenAICompatibleClient(
            settings.llm_base_url,
            settings.llm_api_key,
            settings.llm_model,
            settings.embedding_model,
        )
    return _client


def set_llm(client: LLMClient) -> None:
    """Tests and evals swap in a fake or another provider."""
    global _client
    _client = client
