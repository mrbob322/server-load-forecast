from celery import Celery

from app.config import settings

celery_app = Celery("notify", broker=settings.REDIS_URL, backend=settings.REDIS_URL, include=["app.tasks"])
celery_app.conf.timezone = "UTC"
celery_app.conf.beat_schedule = {
    "check-all-rules": {
        "task": "app.tasks.check_all_rules",
        "schedule": settings.CHECK_INTERVAL_MINUTES * 60,
    },
}
