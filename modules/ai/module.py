from sqlalchemy.ext.asyncio import AsyncSession

from core.features.flags import register_feature
from core.modules import provide
from core.security.dependencies import CurrentUser
from core.security.permission_cache import register_resource
from modules.ai.agents.runner import run_agent
from modules.ai.agents.tools import ToolContext
from modules.ai.contracts.api import AssistantAPI
from modules.ai.llm.client import get_llm
from modules.ai.routes.ai import router as router

name = "ai"


class _Assistant:
    def __init__(self, session: AsyncSession, user: CurrentUser) -> None:
        self.ctx = ToolContext(session, user)

    async def ask(self, question: str) -> str:
        return (await run_agent(get_llm(), self.ctx, question)).answer


def setup() -> None:
    register_resource("AI", ("use",))
    register_feature("ai_assistant", "Chat and search with the AI assistant", {"pro", "enterprise"})
    provide(AssistantAPI, _Assistant)
