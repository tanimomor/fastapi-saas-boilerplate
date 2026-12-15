"""The app. Run:  uvicorn main:asgi_app --reload
(asgi_app = FastAPI + Socket.IO; `app` alone is the plain FastAPI app.)"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import core.realtime.auth  # noqa: F401  (registers the socket "connect" handler)
from core.config import settings
from core.db import engine
from core.exceptions import register_exception_handlers
from core.health import router as health_router
from core.logging_config import configure_logging
from core.middleware.idempotency import IdempotencyMiddleware
from core.middleware.rate_limit import RateLimitMiddleware
from core.middleware.request_context import RequestContextMiddleware
from core.modules import load_modules
from core.observability import init_monitoring
from core.realtime.server import with_socketio
from core.redis import close_redis
from core.tenancy.middleware import TenantMiddleware


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    yield
    await close_redis()
    await engine.dispose()


def create_app() -> FastAPI:
    configure_logging("DEBUG" if settings.debug else "INFO")
    init_monitoring()

    app = FastAPI(title=settings.app_name, lifespan=lifespan)

    # Starlette runs the last added middleware first.
    app.add_middleware(IdempotencyMiddleware)
    app.add_middleware(RateLimitMiddleware)
    app.add_middleware(TenantMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(RequestContextMiddleware)

    register_exception_handlers(app)
    app.include_router(health_router)
    for module in load_modules():
        if module.router is not None:
            app.include_router(module.router, prefix=settings.api_prefix)
    return app


app = create_app()
asgi_app = with_socketio(app)
