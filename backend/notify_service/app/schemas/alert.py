from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class MetricName(str, Enum):
    cpu_percent = "cpu_percent"
    ram_percent = "ram_percent"
    disk_percent = "disk_percent"
    net_mbps = "net_mbps"


class RuleCreate(BaseModel):
    server_id: int
    metric: MetricName = MetricName.cpu_percent
    threshold: float = Field(gt=0, examples=[80])


class RuleUpdate(BaseModel):
    threshold: float | None = Field(default=None, gt=0)
    is_active: bool | None = None


class RuleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    server_id: int
    metric: str
    threshold: float
    is_active: bool
    created_at: datetime


class AlertOut(BaseModel):
    id: int
    rule_id: int
    server_id: int
    server_name: str
    metric: str
    threshold: float
    forecast_id: int | None
    predicted_ts: datetime
    predicted_value: float
    is_read: bool
    created_at: datetime


class CheckResult(BaseModel):
    checked: int
    alerts_created: int
    errors: list[str]


class CheckQueued(BaseModel):
    task_id: str
    detail: str = "Проверка поставлена в очередь Celery"
