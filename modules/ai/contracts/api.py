"""What other modules may ask the AI module, through core.modules.resolve(AssistantAPI)."""

from typing import Protocol


class AssistantAPI(Protocol):
    async def ask(self, question: str) -> str: ...
