import logging

from core import event_bus
from modules.{{module}}.events.{{entity}}_events import {{Entity}}Created

log = logging.getLogger(__name__)


async def on_{{entity}}_created(event: {{Entity}}Created) -> None:
    log.info("{{entity}} created", extra={"event": "{{entity}}_created"})


def register() -> None:
    event_bus.subscribe({{Entity}}Created, on_{{entity}}_created)
