"""Business rules with no database and no FastAPI: easy to unit test."""

from modules.{{module}}.domain.exceptions import AlreadyArchivedError
from modules.{{module}}.domain.value_objects import {{Entity}}Status


def ensure_can_archive(status: {{Entity}}Status) -> None:
    if status == {{Entity}}Status.ARCHIVED:
        raise AlreadyArchivedError()
