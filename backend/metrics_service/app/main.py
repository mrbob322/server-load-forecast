from fastapi import FastAPI
from sqlalchemy import text

from app.database import engine
from app.routers import metrics, servers

app = FastAPI(
    title="Metrics Service",
    description="Серверы и временные ряды их нагрузки: приём замеров и выдача рядов с агрегацией",
)
app.include_router(servers.router)
app.include_router(metrics.router)


@app.get("/health", tags=["service"])
def health():
    return {"status": "ok", "service": "metrics_service"}


@app.get("/health/db", tags=["service"])
def health_db():
    """Проверка подключения к PostgreSQL."""
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return {"status": "ok", "db": "connected"}
