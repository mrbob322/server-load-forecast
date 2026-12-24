from datetime import datetime
from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class MetricName(str, Enum):
    cpu_percent = "cpu_percent"
    ram_percent = "ram_percent"
    disk_percent = "disk_percent"
    net_mbps = "net_mbps"


ModelName = Literal["auto", "seasonal_naive", "moving_average", "holt_winters", "seasonal_ar"]


class ForecastRequest(BaseModel):
    server_id: int
    metric: MetricName = MetricName.cpu_percent
    horizon: int = Field(24, ge=1, le=336, description="Сколько шагов вперёд прогнозировать")
    step_minutes: Literal[5, 15, 30, 60] = Field(60, description="Шаг ряда, мин")
    model: ModelName = Field("auto", description="auto — выбрать лучшую модель по RMSE")
    season: int | None = Field(
        None, ge=2, le=3000,
        description="Длина сезона в шагах. По умолчанию — неделя, если данных хватает (две недели + горизонт), иначе сутки",
    )
    history_days: int = Field(30, ge=2, le=365, description="Сколько последних дней истории использовать")


class CompareRequest(ForecastRequest):
    model: ModelName = "auto"


class ForecastPointOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    ts: datetime
    value: float
    lower: float | None
    upper: float | None


class CandidateOut(BaseModel):
    model: str
    mae: float | None = None
    rmse: float | None = None
    mape: float | None = None
    error: str | None = None


class ForecastOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    server_id: int
    metric: str
    model: str
    horizon: int
    step_minutes: int
    season: int
    train_points: int
    mae: float | None
    rmse: float | None
    mape: float | None
    created_at: datetime
    points: list[ForecastPointOut]
    candidates: list[CandidateOut] | None = None


class ForecastShort(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    server_id: int
    metric: str
    model: str
    horizon: int
    rmse: float | None
    created_at: datetime


class ModelInfo(BaseModel):
    name: str
    description: str
