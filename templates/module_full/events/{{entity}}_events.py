import uuid
from dataclasses import dataclass


@dataclass(frozen=True)
class {{Entity}}Created:
    tenant_id: uuid.UUID
    {{entity}}_id: uuid.UUID


@dataclass(frozen=True)
class {{Entity}}Archived:
    tenant_id: uuid.UUID
    {{entity}}_id: uuid.UUID
