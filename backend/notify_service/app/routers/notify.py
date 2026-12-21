from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user_id
from app.repositories import alert_repository as repo
from app.schemas import AlertOut, CheckQueued, CheckResult, RuleCreate, RuleOut, RuleUpdate
from app.services import alerting

router = APIRouter(prefix="/api/notify", tags=["notify"])


def _alert_out(a) -> AlertOut:
    return AlertOut(
        id=a.id, rule_id=a.rule_id, server_id=a.rule.server_id, server_name=a.rule.server.name,
        metric=a.rule.metric, threshold=a.rule.threshold, forecast_id=a.forecast_id,
        predicted_ts=a.predicted_ts, predicted_value=a.predicted_value,
        is_read=a.is_read, created_at=a.created_at,
    )


# ---------- правила ----------
@router.post("/rules", response_model=RuleOut, status_code=status.HTTP_201_CREATED)
def create_rule(data: RuleCreate, user_id: int = Depends(get_current_user_id), db: Session = Depends(get_db)):
    """Создать правило: сообщить, если прогноз метрики сервера превысит порог."""
    if repo.get_owned_server(db, user_id, data.server_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Сервер не найден")
    if data.metric.value in ("cpu_percent", "ram_percent", "disk_percent") and data.threshold > 100:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Порог для процентной метрики не может быть больше 100")
    return repo.create_rule(db, data.server_id, data.metric.value, data.threshold)


@router.get("/rules", response_model=list[RuleOut])
def list_rules(
    server_id: int | None = Query(None),
    user_id: int = Depends(get_current_user_id), db: Session = Depends(get_db),
):
    return repo.list_rules(db, user_id, server_id)


@router.put("/rules/{rule_id}", response_model=RuleOut)
def update_rule(rule_id: int, data: RuleUpdate, user_id: int = Depends(get_current_user_id),
                db: Session = Depends(get_db)):
    rule = repo.get_owned_rule(db, user_id, rule_id)
    if rule is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Правило не найдено")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(rule, field, value)
    return repo.save(db, rule)


@router.delete("/rules/{rule_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_rule(rule_id: int, user_id: int = Depends(get_current_user_id), db: Session = Depends(get_db)):
    rule = repo.get_owned_rule(db, user_id, rule_id)
    if rule is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Правило не найдено")
    repo.delete(db, rule)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------- оповещения ----------
@router.get("/alerts", response_model=list[AlertOut])
def list_alerts(unread_only: bool = False, user_id: int = Depends(get_current_user_id),
                db: Session = Depends(get_db)):
    """Оповещения пользователя, новые первыми."""
    return [_alert_out(a) for a in repo.list_alerts(db, user_id, unread_only)]


@router.put("/alerts/{alert_id}/read", response_model=AlertOut)
def mark_read(alert_id: int, user_id: int = Depends(get_current_user_id), db: Session = Depends(get_db)):
    alert = repo.get_owned_alert(db, user_id, alert_id)
    if alert is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Оповещение не найдено")
    alert.is_read = True
    return _alert_out(repo.save(db, alert))


# ---------- ручная проверка ----------
@router.post("/check", response_model=CheckResult | CheckQueued)
def check_now(
    sync: bool = Query(False, description="true — выполнить прямо в запросе; false — поставить задачу в очередь Celery"),
    user_id: int = Depends(get_current_user_id), db: Session = Depends(get_db),
):
    """Проверить правила текущего пользователя, не дожидаясь расписания."""
    if sync:
        return alerting.check_rules(db, user_id)
    from app.tasks import check_all_rules  # импорт здесь, чтобы API стартовал и без Celery

    task = check_all_rules.delay(user_id)
    return CheckQueued(task_id=task.id)
