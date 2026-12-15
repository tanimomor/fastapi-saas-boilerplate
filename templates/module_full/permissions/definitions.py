from core.security.permission_cache import register_resource

RESOURCE = "{{Entity}}"
READ = "read"
CREATE = "create"
WRITE = "write"

ACTIONS = (READ, CREATE, WRITE)


def register() -> None:
    register_resource(RESOURCE, ACTIONS)
