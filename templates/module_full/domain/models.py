from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from core.base.model import BaseEntity
from modules.{{module}}.domain import rules
from modules.{{module}}.domain.value_objects import {{Entity}}Status


class {{Entity}}(BaseEntity):
    __tablename__ = "{{module}}"

    name: Mapped[str] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(30), default={{Entity}}Status.ACTIVE, index=True)

    def archive(self) -> None:
        rules.ensure_can_archive({{Entity}}Status(self.status))
        self.status = {{Entity}}Status.ARCHIVED
