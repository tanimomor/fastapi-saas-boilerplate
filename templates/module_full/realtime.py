from core.realtime.channels import forward
from modules.{{module}}.events.{{entity}}_events import {{Entity}}Created


def register() -> None:
    forward({{Entity}}Created, "{{entity}}.created", channel=lambda e: "{{module}}")
