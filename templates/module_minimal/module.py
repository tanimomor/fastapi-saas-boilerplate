from core.security.permission_cache import register_resource
from modules.{{module}}.routes.{{module}} import router as router

name = "{{module}}"


def setup() -> None:
    register_resource("{{Entity}}", ("read", "write"))
