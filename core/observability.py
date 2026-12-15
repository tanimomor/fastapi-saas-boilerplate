"""Error and performance monitoring. Sentry now; OpenTelemetry can be added later."""

import sentry_sdk

from core.config import settings


def init_monitoring() -> None:
    if not settings.sentry_dsn:
        return
    sentry_sdk.init(
        dsn=settings.sentry_dsn,
        environment=settings.environment,
        traces_sample_rate=settings.sentry_traces_sample_rate,
    )
