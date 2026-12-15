"""Events for other services, versioned (add a V2 class instead of changing V1)."""

import uuid
from datetime import UTC, datetime

from pydantic import BaseModel, ConfigDict, Field


class {{Entity}}CreatedV1(BaseModel):
    model_config = ConfigDict(frozen=True)

    event_id: uuid.UUID = Field(default_factory=uuid.uuid4)
    occurred_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    version: int = 1
    tenant_id: uuid.UUID
    {{entity}}_id: uuid.UUID
