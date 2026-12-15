from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession

from core import i18n
from core.modules import provide
from core.security.dependencies import CurrentUser
from modules.{{module}} import realtime
from modules.{{module}}.contracts.api import {{Entity}}API
from modules.{{module}}.events import handlers
from modules.{{module}}.permissions import definitions
from modules.{{module}}.routes.{{module}} import router as router
from modules.{{module}}.services.{{entity}}_service import {{Entity}}Service

name = "{{module}}"


def _api(session: AsyncSession, user: CurrentUser) -> {{Entity}}API:
    return {{Entity}}Service(session)


def setup() -> None:
    i18n.load_folder(Path(__file__).parent / "localizations")
    definitions.register()
    handlers.register()
    realtime.register()
    provide({{Entity}}API, _api)
