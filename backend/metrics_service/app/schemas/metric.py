from datetime import datetime, timezone
from enum import Enum

from pydantic import BaseModel, Field, field_validator


class MetricName(str, Enum):
    cpu_percent = "cpu_percent"
    ram_percent = "ram_percent"
    disk_percent = "disk_percent"
    net_mbps = "net_mbps"


class MetricPoint(BaseModel):
    """Один замер. Время хранится в UTC; если пришло со смещением, оно приводится к UTC."""

    ts: datetime
    cpu_percent: float | None = Field(default=None, ge=0, le=100)
    ram_percent: float | None = Field(default=None, ge=0, le=100)
    disk_percent: float | None = Field(default=None, ge=0, le=100)
    net_mbps: float | None = Field(default=None, ge=0)

    @field_validator("ts")
    @classmethod
    def to_naive_utc(cls, v: datetime) -> datetime:
        if v.tzinfo is not None:
            v = v.astimezone(timezone.utc).replace(tzinfo=None)
        return v


class MetricBatch(BaseModel):
    points: list[MetricPoint] = Field(min_length=1, max_length=5000)


class IngestResult(BaseModel):
    received: int
    inserted: int  # повторы по (server_id, ts) пропускаются


class SeriesPoint(BaseModel):
    ts: datetime
    value: float


class SeriesOut(BaseModel):
    metric: MetricName
    step_minutes: int
    points: list[SeriesPoint]


class MetricStat(BaseModel):
    avg: float | None
    max: float | None


class SummaryOut(BaseModel):
    points_count: int
    first_ts: datetime | None
    last_ts: datetime | None
    cpu_percent: MetricStat
    ram_percent: MetricStat
    disk_percent: MetricStat
    net_mbps: MetricStat
