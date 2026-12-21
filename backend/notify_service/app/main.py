from fastapi import FastAPI
from sqlalchemy import text

from app.database import engine
from app.routers import notify

app = FastAPI(
    title="Notify Service",
    description="Пороги нагрузки и оповещения: если прогноз превышает порог, создаётся оповещение. "
                "Периодическую проверку выполняют Celery worker и beat.",
)
app.include_router(notify.router)


@app.get("/health", tags=["service"])
def health():
    return {"status": "ok", "service": "notify_service"}


@app.get("/health/db", tags=["service"])
def health_db():
    """Проверка подключения к PostgreSQL."""
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return {"status": "ok", "db": "connected"}
