"""What the API accepts and returns, and what other modules receive.
Amounts are whole poisha (integers), never floats."""

import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field

from core.base.helpers import Poisha


class OrderLineIn(BaseModel):
    item_name: str = Field(min_length=1, max_length=200)
    qty: int = Field(gt=0)
    rate: int = Field(ge=0, description="Price of one, in poisha")


class OrderCreate(BaseModel):
    customer_id: uuid.UUID
    lines: list[OrderLineIn] = Field(min_length=1)
    notes: str | None = Field(default=None, max_length=1000)


class OrderUpdate(BaseModel):
    notes: str | None = Field(default=None, max_length=1000)


class OrderLinePublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    item_name: str
    qty: int
    rate: Poisha
    amount: Poisha


class OrderPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    number: str
    status: str
    customer_id: uuid.UUID
    posting_date: date
    total: Poisha
    notes: str | None
    lines: list[OrderLinePublic]
    created_at: datetime


class OrderSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    number: str
    status: str
    total: Poisha
