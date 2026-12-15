from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from core.db import get_db
from core.features.dependencies import require_feature
from core.security.dependencies import CurrentUser, require_permission
from modules.ai.agents.runner import run_agent
from modules.ai.agents.tools import ToolContext
from modules.ai.contracts.schemas import (
    ChatRequest,
    ChatResponse,
    ForecastRequest,
    ForecastResponse,
    SearchHit,
    SearchRequest,
)
from modules.ai.llm.client import LLMClient, get_llm
from modules.ai.ml.forecasting.features import daily_series
from modules.ai.ml.forecasting.predict import forecast
from modules.ai.ml.forecasting.train import fit
from modules.ai.rag.retriever import retrieve

router = APIRouter(prefix="/ai", tags=["ai"])

AssistantOn = Depends(require_feature("ai_assistant"))

DB = Annotated[AsyncSession, Depends(get_db)]
LLM = Annotated[LLMClient, Depends(get_llm)]
CanUse = Annotated[CurrentUser, Depends(require_permission("AI", "use"))]


@router.post("/chat", dependencies=[AssistantOn])
async def chat(data: ChatRequest, db: DB, llm: LLM, user: CanUse) -> ChatResponse:
    result = await run_agent(llm, ToolContext(db, user), data.question)
    return ChatResponse(answer=result.answer, tool_calls=result.tool_calls)


@router.post("/search", dependencies=[AssistantOn])
async def search(data: SearchRequest, db: DB, llm: LLM, user: CanUse) -> list[SearchHit]:
    hits = await retrieve(db, llm, data.query, data.k)
    return [SearchHit(**vars(h)) for h in hits]


@router.post("/forecast")
async def demand_forecast(data: ForecastRequest, user: CanUse) -> ForecastResponse:
    days = sorted(p.day for p in data.history)
    series = daily_series(((p.day, p.qty) for p in data.history), days[0], days[-1])
    model = fit(series)
    return ForecastResponse(model=model, forecast=forecast(model, data.days))
