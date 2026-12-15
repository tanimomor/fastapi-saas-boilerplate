import uuid

from core.base.service import CrudService
from core.event_bus import commit_and_publish, record
from modules.{{module}}.contracts.schemas import (
    {{Entity}}Create,
    {{Entity}}Public,
    {{Entity}}Update,
)
from modules.{{module}}.domain.models import {{Entity}}
from modules.{{module}}.events.{{entity}}_events import {{Entity}}Archived, {{Entity}}Created
from modules.{{module}}.infrastructure.repository import {{Entity}}Repository


class {{Entity}}Service(CrudService[{{Entity}}, {{Entity}}Create, {{Entity}}Update, {{Entity}}Public]):
    """create / get / list / update come from CrudService; add this module's own actions."""

    repository_class = {{Entity}}Repository
    public_schema = {{Entity}}Public
    not_found_code = "{{module}}.not_found"

    def created_event(self, entity: {{Entity}}) -> {{Entity}}Created:
        return {{Entity}}Created(entity.tenant_id, entity.id)

    async def archive(self, id_: uuid.UUID) -> {{Entity}}Public:
        entity: {{Entity}} = await self.get_entity(id_)
        entity.archive()
        record(self.session, {{Entity}}Archived(entity.tenant_id, entity.id))
        await commit_and_publish(self.session)
        return self.to_public(entity)
