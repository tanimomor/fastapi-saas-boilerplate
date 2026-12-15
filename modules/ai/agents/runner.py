"""The agent loop: ask the model; if it calls tools, run them and give it the
results; stop when it answers in words or after max_steps."""

import json
from dataclasses import dataclass, field
from typing import Any

from modules.ai.agents.tools import ToolContext, as_openai_tools, run_tool, tools_for
from modules.ai.llm.client import LLMClient, Message
from modules.ai.prompts import load_prompt


@dataclass
class AgentAnswer:
    answer: str
    tool_calls: list[dict[str, Any]] = field(default_factory=list)


async def run_agent(
    llm: LLMClient, ctx: ToolContext, question: str, max_steps: int = 5
) -> AgentAnswer:
    tools = as_openai_tools(tools_for(ctx.user))
    messages: list[Message] = [
        {"role": "system", "content": load_prompt("order_assistant")},
        {"role": "user", "content": question},
    ]
    used: list[dict[str, Any]] = []
    for _ in range(max_steps):
        result = await llm.chat(messages, tools or None)
        if not result.tool_calls:
            return AgentAnswer(answer=result.content or "", tool_calls=used)
        messages.append(
            {
                "role": "assistant",
                "content": result.content,
                "tool_calls": [
                    {
                        "id": c.id,
                        "type": "function",
                        "function": {"name": c.name, "arguments": json.dumps(c.arguments)},
                    }
                    for c in result.tool_calls
                ],
            }
        )
        for call in result.tool_calls:
            output = await run_tool(ctx, call.name, call.arguments)
            used.append({"name": call.name, "arguments": call.arguments})
            messages.append(
                {"role": "tool", "tool_call_id": call.id, "content": json.dumps(output)}
            )
    return AgentAnswer(answer="I could not finish this in time.", tool_calls=used)
