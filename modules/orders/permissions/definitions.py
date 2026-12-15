"""This module's resource and actions. Sent to the auth service, whose admin
screen then lists them (like a DocType in Frappe's Role Permission Manager)."""

from core.security.permission_cache import register_resource

RESOURCE = "Order"
READ = "read"
READ_ALL = "read_all"  # see every order of the tenant, not only one's own
CREATE = "create"
WRITE = "write"
CANCEL = "cancel"

ACTIONS = (READ, READ_ALL, CREATE, WRITE, CANCEL)


def register() -> None:
    register_resource(RESOURCE, ACTIONS)
