from datetime import datetime

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.models import Forecast, ForecastPoint, Server

# Белый список колонок таблицы metrics (имя подставляется в SQL только из него)
METRIC_COLUMNS = {"cpu_percent", "ram_percent", "disk_percent", "net_mbps"}


def get_owned_server(db: Session, user_id: int, server_id: int) -> Server | None:
    return db.scalar(select(Server).where(Server.id == server_id, Server.user_id == user_id))


def load_series(db: Session, server_id: int, metric: str, step_minutes: int, since: datetime | None):
    """Ряд метрики, усреднённый по интервалам step_minutes (читает таблицу metrics напрямую)."""
    if metric not in METRIC_COLUMNS:
        raise ValueError("Неизвестная метрика")
    sql = text(f"""
        SELECT date_bin(make_interval(mins => :step), ts, TIMESTAMP '2000-01-01') AS bucket,
               AVG({metric}) AS value
        FROM metrics
        WHERE server_id = :sid AND {metric} IS NOT NULL
          AND (CAST(:since AS TIMESTAMP) IS NULL OR ts >= :since)
        GROUP BY bucket
        ORDER BY bucket
    """)
    rows = db.execute(sql, {"step": step_minutes, "sid": server_id, "since": since})
    return [(r.bucket, float(r.value)) for r in rows]


def last_metric_ts(db: Session, server_id: int) -> datetime | None:
    return db.scalar(text("SELECT MAX(ts) FROM metrics WHERE server_id = :sid"), {"sid": server_id})


def save(db: Session, forecast: Forecast) -> Forecast:
    db.add(forecast)
    db.commit()
    db.refresh(forecast)
    return forecast


def get_owned_forecast(db: Session, user_id: int, forecast_id: int) -> Forecast | None:
    return db.scalar(
        select(Forecast).join(Server, Server.id == Forecast.server_id)
        .where(Forecast.id == forecast_id, Server.user_id == user_id)
    )


def list_for_server(db: Session, server_id: int, limit: int = 50) -> list[Forecast]:
    return list(db.scalars(
        select(Forecast).where(Forecast.server_id == server_id)
        .order_by(Forecast.id.desc()).limit(limit)
    ))


def delete(db: Session, forecast: Forecast) -> None:
    db.delete(forecast)
    db.commit()


__all__ = ["ForecastPoint"]
