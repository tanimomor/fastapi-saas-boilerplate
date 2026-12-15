from core.base.repository import BaseRepository
from modules.{{module}}.domain.models import {{Entity}}


class {{Entity}}Repository(BaseRepository[{{Entity}}]):
    model = {{Entity}}
