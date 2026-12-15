"""Tools an agent may call. Each tool calls another module only through its
contract, and runs with the asking user's permissions: an agent can never do
more than the user could do in the app."""

import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from core.modules import resolve
from core.security.dependencies import CurrentUser
from modules.orders.contracts.api import OrdersAPI


@dataclass(frozen=True)
class ToolContext:
    session: AsyncSession
    user: CurrentUser


Handler = Callable[[ToolContext, dict[str, Any]], Awaitable[Any]]


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    parameters: dict[str, Any]
    permission: tuple[str, str]
    handler: Handler


async def _get_order_summary(ctx: ToolContext, args: dict[str, Any]) -> Any:
    try:
        order_id = uuid.UUID(str(args.get("order_id", "")))
    except ValueError:
        return {"error": "order_id is not a valid id"}
    orders = resolve(OrdersAPI)(ctx.session, ctx.user)
    summary = await orders.get_order_summary(order_id)
    return summary.model_dump(mode="json") if summary else {"error": "order not found"}


TOOLS: dict[str, Tool] = {
    tool.name: tool
    for tool in [
        Tool(
            name="get_order_summary",
            description="Number, status and total (in poisha) of one order.",
            parameters={
                "type": "object",
                "properties": {"order_id": {"type": "string", "description": "Order id"}},
                "required": ["order_id"],
            },
            permission=("Order", "read"),
            handler=_get_order_summary,
        ),
    ]
}


def tools_for(user: CurrentUser) -> list[Tool]:
    """Only the tools this user is allowed to use are shown to the model."""
    return [t for t in TOOLS.values() if user.can(*t.permission)]


def as_openai_tools(tools: list[Tool]) -> list[dict[str, Any]]:
    return [
        {
            "type": "function",
            "function": {"name": t.name, "description": t.description, "parameters": t.parameters},
        }
        for t in tools
    ]


async def run_tool(ctx: ToolContext, name: str, args: dict[str, Any]) -> Any:
    tool = TOOLS.get(name)
    if tool is None or not ctx.user.can(*tool.permission):
        return {"error": f"tool {name} is not available"}
    return await tool.handler(ctx, args)
