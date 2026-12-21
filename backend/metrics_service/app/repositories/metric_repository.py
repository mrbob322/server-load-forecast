from datetime import datetime

from sqlalchemy import func, select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models import METRIC_COLUMNS, Metric


def insert_batch(db: Session, server_id: int, points: list[dict]) -> int:
    """Пакетная вставка. Повторы по (server_id, ts) пропускаются. Возвращает число вставленных строк."""
    rows = [{"server_id": server_id, **p} for p in points]
    stmt = insert(Metric).values(rows).on_conflict_do_nothing(constraint="uq_metrics_server_ts")
    result = db.execute(stmt)
    db.commit()
    return result.rowcount


def aggregate_series(
    db: Session, server_id: int, metric: str, step_minutes: int,
    dt_from: datetime | None, dt_to: datetime | None,
) -> list[tuple[datetime, float]]:
    """Среднее значение метрики по интервалам step_minutes (date_bin, PostgreSQL 14+).

    Имя колонки берётся только из белого списка METRIC_COLUMNS, поэтому подстановка безопасна.
    """
    column = METRIC_COLUMNS[metric].key
    sql = text(f"""
        SELECT date_bin(make_interval(mins => :step), ts, TIMESTAMP '2000-01-01') AS bucket,
               AVG({column}) AS value
        FROM metrics
        WHERE server_id = :sid AND {column} IS NOT NULL
          AND (CAST(:dt_from AS TIMESTAMP) IS NULL OR ts >= :dt_from)
          AND (CAST(:dt_to AS TIMESTAMP) IS NULL OR ts < :dt_to)
        GROUP BY bucket
        ORDER BY bucket
    """)
    rows = db.execute(sql, {"step": step_minutes, "sid": server_id, "dt_from": dt_from, "dt_to": dt_to})
    return [(r.bucket, float(r.value)) for r in rows]


def summary(db: Session, server_id: int):
    stmt = select(
        func.count(Metric.id), func.min(Metric.ts), func.max(Metric.ts),
        func.avg(Metric.cpu_percent), func.max(Metric.cpu_percent),
        func.avg(Metric.ram_percent), func.max(Metric.ram_percent),
        func.avg(Metric.disk_percent), func.max(Metric.disk_percent),
        func.avg(Metric.net_mbps), func.max(Metric.net_mbps),
    ).where(Metric.server_id == server_id)
    return db.execute(stmt).one()
