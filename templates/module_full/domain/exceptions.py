from core.exceptions import ConflictError, NotFoundError


class {{Entity}}NotFoundError(NotFoundError):
    default_code = "{{module}}.not_found"


class AlreadyArchivedError(ConflictError):
    default_code = "{{module}}.already_archived"
