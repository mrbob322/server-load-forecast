from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models import Alert, AlertRule, Server


def get_owned_server(db: Session, user_id: int, server_id: int) -> Server | None:
    return db.scalar(select(Server).where(Server.id == server_id, Server.user_id == user_id))


# ---- правила ----
def create_rule(db: Session, server_id: int, metric: str, threshold: float) -> AlertRule:
    rule = AlertRule(server_id=server_id, metric=metric, threshold=threshold)
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return rule


def get_owned_rule(db: Session, user_id: int, rule_id: int) -> AlertRule | None:
    return db.scalar(
        select(AlertRule).join(Server, Server.id == AlertRule.server_id)
        .where(AlertRule.id == rule_id, Server.user_id == user_id)
    )


def list_rules(db: Session, user_id: int, server_id: int | None = None) -> list[AlertRule]:
    stmt = (select(AlertRule).join(Server, Server.id == AlertRule.server_id)
            .where(Server.user_id == user_id).order_by(AlertRule.id))
    if server_id is not None:
        stmt = stmt.where(AlertRule.server_id == server_id)
    return list(db.scalars(stmt))


def list_active_rules(db: Session, user_id: int | None = None) -> list[AlertRule]:
    stmt = (select(AlertRule).options(joinedload(AlertRule.server))
            .where(AlertRule.is_active.is_(True)).order_by(AlertRule.id))
    if user_id is not None:
        stmt = stmt.join(Server, Server.id == AlertRule.server_id).where(Server.user_id == user_id)
    return list(db.scalars(stmt))


def save(db: Session, obj):
    db.commit()
    db.refresh(obj)
    return obj


def delete(db: Session, obj) -> None:
    db.delete(obj)
    db.commit()


# ---- оповещения ----
def alert_exists(db: Session, rule_id: int, predicted_ts: datetime) -> bool:
    return db.scalar(
        select(Alert.id).where(Alert.rule_id == rule_id, Alert.predicted_ts == predicted_ts)
    ) is not None


def create_alert(db: Session, rule_id: int, forecast_id: int | None,
                 predicted_ts: datetime, predicted_value: float) -> Alert:
    alert = Alert(rule_id=rule_id, forecast_id=forecast_id,
                  predicted_ts=predicted_ts, predicted_value=predicted_value)
    db.add(alert)
    db.commit()
    db.refresh(alert)
    return alert


def list_alerts(db: Session, user_id: int, unread_only: bool = False) -> list[Alert]:
    stmt = (select(Alert).join(AlertRule, AlertRule.id == Alert.rule_id)
            .join(Server, Server.id == AlertRule.server_id)
            .options(joinedload(Alert.rule).joinedload(AlertRule.server))
            .where(Server.user_id == user_id).order_by(Alert.id.desc()))
    if unread_only:
        stmt = stmt.where(Alert.is_read.is_(False))
    return list(db.scalars(stmt))


def get_owned_alert(db: Session, user_id: int, alert_id: int) -> Alert | None:
    return db.scalar(
        select(Alert).join(AlertRule, AlertRule.id == Alert.rule_id)
        .join(Server, Server.id == AlertRule.server_id)
        .options(joinedload(Alert.rule).joinedload(AlertRule.server))
        .where(Alert.id == alert_id, Server.user_id == user_id)
    )
