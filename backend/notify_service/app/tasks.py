from app.celery_app import celery_app
from app.database import SessionLocal
from app.services import alerting


@celery_app.task(name="app.tasks.check_all_rules")
def check_all_rules(user_id: int | None = None) -> dict:
    """Проверка правил: по расписанию (celery beat) для всех или по запросу для одного пользователя."""
    db = SessionLocal()
    try:
        return alerting.check_rules(db, user_id)
    finally:
        db.close()
