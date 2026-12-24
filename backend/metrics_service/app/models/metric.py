from datetime import datetime

from sqlalchemy import BigInteger, DateTime, Float, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Metric(Base):
    """Одна точка временного ряда: замер нагрузки сервера в момент времени ts (UTC)."""

    __tablename__ = "metrics"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    server_id: Mapped[int] = mapped_column(ForeignKey("servers.id", ondelete="CASCADE"), nullable=False)
    ts: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    cpu_percent: Mapped[float | None] = mapped_column(Float)
    ram_percent: Mapped[float | None] = mapped_column(Float)
    disk_percent: Mapped[float | None] = mapped_column(Float)
    net_mbps: Mapped[float | None] = mapped_column(Float)


# Допустимые метрики: имя в API -> колонка таблицы metrics
METRIC_COLUMNS = {
    "cpu_percent": Metric.cpu_percent,
    "ram_percent": Metric.ram_percent,
    "disk_percent": Metric.disk_percent,
    "net_mbps": Metric.net_mbps,
}
