"""Проверка правил: строим прогноз и создаём оповещение, если он превышает порог."""
from sqlalchemy.orm import Session

from app.models import AlertRule
from app.repositories import alert_repository as repo
from app.services import forecast_client
from app.services.threshold import first_exceeding


def evaluate_rule(db: Session, rule: AlertRule) -> bool:
    """Возвращает True, если создано новое оповещение.

    Повторное оповещение на то же predicted_ts по тому же правилу не создаётся,
    поэтому периодическая проверка не засыпает пользователя дублями.
    """
    forecast = forecast_client.run_forecast(rule.server.user_id, rule.server_id, rule.metric)
    hit = first_exceeding(forecast["points"], rule.threshold)
    if hit is None or repo.alert_exists(db, rule.id, hit["ts"]):
        return False
    repo.create_alert(db, rule.id, forecast["id"], hit["ts"], hit["value"])
    return True


def check_rules(db: Session, user_id: int | None = None) -> dict:
    """Проверяет все активные правила (или правила одного пользователя)."""
    rules = repo.list_active_rules(db, user_id)
    created, errors = 0, []
    for rule in rules:
        try:
            if evaluate_rule(db, rule):
                created += 1
        except forecast_client.ForecastError as exc:
            errors.append(f"правило {rule.id}: {exc}")
    return {"checked": len(rules), "alerts_created": created, "errors": errors}
