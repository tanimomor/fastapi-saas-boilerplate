"""How the app loads this module (see core/modules.py)."""

from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession

from core import i18n
from core.modules import provide
from core.security.dependencies import CurrentUser
from modules.orders import realtime
from modules.orders.contracts.api import OrdersAPI
from modules.orders.events import handlers
from modules.orders.permissions import definitions
from modules.orders.routes.orders import router as router
from modules.orders.services.order_service import OrderService

name = "orders"


def _orders_api(session: AsyncSession, user: CurrentUser) -> OrdersAPI:
    return OrderService(session, user)


def setup() -> None:
    i18n.load_folder(Path(__file__).parent / "localizations")
    definitions.register()
    handlers.register()
    realtime.register()
    provide(OrdersAPI, _orders_api)
