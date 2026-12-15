"""Errors that services raise, and the one handler that turns them into responses.

Services never build HTTP responses: they raise e.g. NotFoundError("orders.not_found"),
and the handler answers 404 with the message in the caller's language.
"""

import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from core.i18n import pick_language, translate

log = logging.getLogger(__name__)


class AppError(Exception):
    status_code = 400
    default_code = "bad_request"

    def __init__(self, code: str | None = None, **params: object) -> None:
        self.code = code or self.default_code
        self.params = params
        super().__init__(self.code)


class BadRequestError(AppError):
    status_code = 400
    default_code = "bad_request"


class UnauthorizedError(AppError):
    status_code = 401
    default_code = "unauthorized"


class ForbiddenError(AppError):
    status_code = 403
    default_code = "forbidden"


class NotFoundError(AppError):
    status_code = 404
    default_code = "not_found"


class ConflictError(AppError):
    status_code = 409
    default_code = "conflict"


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
        lang = pick_language(request.headers.get("accept-language"))
        body = {"error": {"code": exc.code, "message": translate(exc.code, lang, **exc.params)}}
        headers = {"WWW-Authenticate": "Bearer"} if exc.status_code == 401 else None
        return JSONResponse(body, status_code=exc.status_code, headers=headers)
