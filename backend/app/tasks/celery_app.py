"""Celery application configuration for DocFlow async tasks."""

from celery import Celery
from app.config import settings

celery_app = Celery(
    "docflow",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="Asia/Shanghai",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    result_expires=86400,  # 24h TTL
    task_annotations={
        "app.tasks.translation_task.translate_document": {"rate_limit": "2/m"},
        "app.tasks.ocr_task.ocr_batch": {"rate_limit": "5/m"},
    },
)
