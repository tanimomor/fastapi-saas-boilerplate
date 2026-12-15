"""Celery tasks of this module. Pass ids, not objects; make each task safe to run twice."""

import logging

from core.celery_app import celery

log = logging.getLogger(__name__)


@celery.task(name="{{module}}.example")
def example(id_: str) -> None:
    log.info("{{module}} example task")
