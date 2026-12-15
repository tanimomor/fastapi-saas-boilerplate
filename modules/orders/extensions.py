"""Places where one client may need different logic, without an `if tenant == ...`
in the core code. Default behaviour lives here; a client's own version is
registered for its tenant (e.g. from a customizations/ package).

    register_pricing(acme_tenant_id, AcmePricing())
"""

import uuid
from typing import Protocol

from core.base.helpers import Money
from modules.orders.domain import rules


class PricingStrategy(Protocol):
    def line_amount(self, qty: int, rate: Money) -> Money: ...


class DefaultPricing:
    def line_amount(self, qty: int, rate: Money) -> Money:
        return rules.line_amount(qty, rate)


_pricing: dict[uuid.UUID, PricingStrategy] = {}
_default = DefaultPricing()


def register_pricing(tenant_id: uuid.UUID, strategy: PricingStrategy) -> None:
    _pricing[tenant_id] = strategy


def pricing_for(tenant_id: uuid.UUID) -> PricingStrategy:
    return _pricing.get(tenant_id, _default)
