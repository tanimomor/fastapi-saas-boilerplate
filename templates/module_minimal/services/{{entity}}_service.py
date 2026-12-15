from core.base.service import CrudService
from modules.{{module}}.contracts.schemas import (
    {{Entity}}Create,
    {{Entity}}Public,
    {{Entity}}Update,
)
from modules.{{module}}.domain.models import {{Entity}}
from modules.{{module}}.infrastructure.repository import {{Entity}}Repository


class {{Entity}}Service(CrudService[{{Entity}}, {{Entity}}Create, {{Entity}}Update, {{Entity}}Public]):
    repository_class = {{Entity}}Repository
    public_schema = {{Entity}}Public
