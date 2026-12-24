"""Бизнес-логика: загрузка ряда из БД -> подготовка -> конвейер моделей -> сохранение результата."""
from datetime import timedelta

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.ml import pipeline
from app.ml.series import to_regular_grid
from app.models import Forecast, ForecastPoint
from app.repositories import forecast_repository as repo
from app.schemas import ForecastRequest

PERCENT_METRICS = {"cpu_percent", "ram_percent", "disk_percent"}


def _bounds(metric: str):
    return (0.0, 100.0) if metric in PERCENT_METRICS else (0.0, None)


def get_owned_server_or_404(db: Session, user_id: int, server_id: int):
    server = repo.get_owned_server(db, user_id, server_id)
    if server is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Сервер не найден")
    return server


def _prepare(db: Session, user_id: int, req: ForecastRequest):
    """Проверяет доступ, достаёт ряд и приводит его к сетке с постоянным шагом."""
    get_owned_server_or_404(db, user_id, req.server_id)
    last_ts = repo.last_metric_ts(db, req.server_id)
    if last_ts is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "У сервера нет накопленных метрик")

    since = last_ts - timedelta(days=req.history_days)
    rows = repo.load_series(db, req.server_id, req.metric.value, req.step_minutes, since)
    if not rows:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Нет данных по выбранной метрике")
    timestamps, values, filled = to_regular_grid(rows, req.step_minutes)
    # Сезон не задан: неделя, если данных хватает, иначе сутки
    season = req.season or pipeline.default_season(req.step_minutes, len(values), req.horizon)
    return timestamps, values, season


def compare(db: Session, user_id: int, req: ForecastRequest) -> list[dict]:
    _, values, season = _prepare(db, user_id, req)
    try:
        return pipeline.compare_models(values, season, req.horizon)
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc))


def run(db: Session, user_id: int, req: ForecastRequest) -> Forecast:
    timestamps, values, season = _prepare(db, user_id, req)
    lower, upper = _bounds(req.metric.value)
    try:
        result = pipeline.run_forecast(values, req.model, season, req.horizon, lower, upper)
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc))

    step = timedelta(minutes=req.step_minutes)
    last = timestamps[-1]
    forecast = Forecast(
        server_id=req.server_id, metric=req.metric.value, model=result["model"],
        horizon=req.horizon, step_minutes=req.step_minutes, season=season,
        train_points=len(values), **result["metrics"],
    )
    forecast.points = [
        ForecastPoint(ts=last + step * (i + 1), value=float(v), lower=float(lo), upper=float(up))
        for i, (v, lo, up) in enumerate(zip(result["predictions"], result["lower"], result["upper"]))
    ]
    saved = repo.save(db, forecast)
    saved.candidates = result["candidates"]  # не хранится в БД, возвращается только при запуске
    return saved
