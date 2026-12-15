"""What other modules may ask this module (through core.modules.resolve)."""

import uuid
from typing import Protocol

from modules.{{module}}.contracts.schemas import {{Entity}}Public


class {{Entity}}API(Protocol):
    async def get(self, id_: uuid.UUID) -> {{Entity}}Public: ...
