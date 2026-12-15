"""Celery: background jobs. Start a worker with
    celery -A core.celery_app worker -l info -Q default,ai
and the scheduler with
    celery -A core.celery_app beat -l info
"""

from celery import Celery
from celery.signals import worker_process_init

from core.config import settings

celery = Celery(
    "app",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
)
celery.conf.update(
    task_default_queue="default",
    task_routes={"ai.*": {"queue": "ai"}},
    task_acks_late=True,  # a task that dies mid-way is given to another worker
    worker_prefetch_multiplier=1,
    task_always_eager=settings.is_test,
    timezone="UTC",
)
celery.autodiscover_tasks([f"modules.{name}" for name in settings.installed_modules])


@worker_process_init.connect
def _load_modules(**_: object) -> None:
    """Workers are separate processes: they register event handlers too."""
    from core.modules import load_modules

    load_modules()
