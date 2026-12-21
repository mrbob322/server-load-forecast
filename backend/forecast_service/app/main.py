from fastapi import FastAPI
from sqlalchemy import text

from app.database import engine
from app.routers import forecast

app = FastAPI(
    title="Forecast Service",
    description="Прогнозирование нагрузки на сервер по временным рядам метрик: "
                "сравнение моделей, выбор лучшей, сохранение прогноза",
)
app.include_router(forecast.router)


@app.get("/health", tags=["service"])
def health():
    return {"status": "ok", "service": "forecast_service"}


@app.get("/health/db", tags=["service"])
def health_db():
    """Проверка подключения к PostgreSQL."""
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return {"status": "ok", "db": "connected"}
