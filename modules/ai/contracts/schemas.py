import uuid
from datetime import date
from typing import Any

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000)


class ChatResponse(BaseModel):
    answer: str
    tool_calls: list[dict[str, Any]]


class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=1000)
    k: int = Field(default=5, ge=1, le=20)


class SearchHit(BaseModel):
    content: str
    source_type: str
    source_id: uuid.UUID
    score: float


class SalesPoint(BaseModel):
    day: date
    qty: int = Field(ge=0)


class ForecastRequest(BaseModel):
    history: list[SalesPoint] = Field(min_length=2)
    days: int = Field(default=7, ge=1, le=90)


class ForecastResponse(BaseModel):
    model: dict[str, Any]
    forecast: list[float]
