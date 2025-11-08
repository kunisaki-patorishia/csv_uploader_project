import os
from celery import Celery

BROKER = os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0")
celery_app = Celery("worker", broker=BROKER, backend=BROKER)
celery_app.conf.task_acks_late = True
celery_app.conf.worker_prefetch_multiplier = 1

# import tasks module so Celery finds tasks
from . import tasks  # noqa
