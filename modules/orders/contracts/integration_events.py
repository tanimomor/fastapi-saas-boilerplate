"""Events for other services (sent through a broker such as RabbitMQ).
Versioned: change a field in a new class (V2) so old consumers keep working."""

import uuid
from datetime import UTC, datetime

from pydantic import BaseModel, ConfigDict, Field


class OrderPlacedV1(BaseModel):
    model_config = ConfigDict(frozen=True)

    event_id: uuid.UUID = Field(default_factory=uuid.uuid4)
    occurred_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    version: int = 1
    tenant_id: uuid.UUID
    order_id: uuid.UUID
    number: str
    total_poisha: int
