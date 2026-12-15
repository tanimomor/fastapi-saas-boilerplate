from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from core.base.model import BaseEntity


class {{Entity}}(BaseEntity):
    __tablename__ = "{{module}}"

    name: Mapped[str] = mapped_column(String(200))
