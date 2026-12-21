from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user_id
from app.repositories import metric_repository as repo
from app.schemas import (
    IngestResult, MetricBatch, MetricName, MetricStat, SeriesOut, SeriesPoint, SummaryOut,
)
from app.services.access import get_owned_server

router = APIRouter(prefix="/api/servers/{server_id}/metrics", tags=["metrics"])

ALLOWED_STEPS = (1, 5, 15, 30, 60, 180, 360, 1440)


def _naive_utc(dt: datetime | None) -> datetime | None:
    if dt is not None and dt.tzinfo is not None:
        return dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


@router.post("", response_model=IngestResult, status_code=status.HTTP_201_CREATED)
def ingest(
    server_id: int, batch: MetricBatch,
    user_id: int = Depends(get_current_user_id), db: Session = Depends(get_db),
):
    """Загрузить пачку замеров (до 5000 точек). Повторные замеры с тем же временем пропускаются."""
    get_owned_server(db, user_id, server_id)
    points = [p.model_dump() for p in batch.points]
    inserted = repo.insert_batch(db, server_id, points)
    return IngestResult(received=len(points), inserted=inserted)


@router.get("", response_model=SeriesOut)
def get_series(
    server_id: int,
    metric: MetricName = MetricName.cpu_percent,
    step_minutes: int = Query(60, description=f"Шаг агрегации, мин. Допустимо: {ALLOWED_STEPS}"),
    date_from: datetime | None = Query(None, description="Начало периода (включительно), UTC"),
    date_to: datetime | None = Query(None, description="Конец периода (не включая), UTC"),
    user_id: int = Depends(get_current_user_id), db: Session = Depends(get_db),
):
    """Временной ряд метрики, усреднённый по интервалам step_minutes."""
    get_owned_server(db, user_id, server_id)
    if step_minutes not in ALLOWED_STEPS:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, f"step_minutes должен быть одним из {ALLOWED_STEPS}")
    rows = repo.aggregate_series(db, server_id, metric.value, step_minutes, _naive_utc(date_from), _naive_utc(date_to))
    return SeriesOut(
        metric=metric, step_minutes=step_minutes,
        points=[SeriesPoint(ts=ts, value=v) for ts, v in rows],
    )


@router.get("/summary", response_model=SummaryOut)
def get_summary(server_id: int, user_id: int = Depends(get_current_user_id), db: Session = Depends(get_db)):
    """Сводка по накопленным данным: сколько точек, за какой период, средние и максимумы."""
    get_owned_server(db, user_id, server_id)
    r = repo.summary(db, server_id)
    f = lambda v: None if v is None else float(v)  # noqa: E731
    return SummaryOut(
        points_count=r[0], first_ts=r[1], last_ts=r[2],
        cpu_percent=MetricStat(avg=f(r[3]), max=f(r[4])),
        ram_percent=MetricStat(avg=f(r[5]), max=f(r[6])),
        disk_percent=MetricStat(avg=f(r[7]), max=f(r[8])),
        net_mbps=MetricStat(avg=f(r[9]), max=f(r[10])),
    )
