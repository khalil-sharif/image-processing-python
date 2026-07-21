"""Celery application factory for asynchronous batch processing."""
from __future__ import annotations

from celery import Celery

from src.config import settings

celery_app = Celery(
    "image_processing",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=["src.tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    task_track_started=True,
    result_expires=3600,
    worker_max_tasks_per_child=50,
)
