from core.exceptions import ConflictError, NotFoundError


class OrderNotFoundError(NotFoundError):
    default_code = "orders.not_found"


class InvalidStatusChangeError(ConflictError):
    default_code = "orders.invalid_status_change"
