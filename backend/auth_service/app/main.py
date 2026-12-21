from fastapi import FastAPI
from sqlalchemy import text

from app.database import engine
from app.routers import auth

app = FastAPI(title="Auth Service", description="Регистрация, вход и выдача JWT")
app.include_router(auth.router)


@app.get("/health", tags=["service"])
def health():
    return {"status": "ok", "service": "auth_service"}


@app.get("/health/db", tags=["service"])
def health_db():
    """Проверка подключения к PostgreSQL."""
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return {"status": "ok", "db": "connected"}
