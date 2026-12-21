"""Клиент forecast_service. Токен выпускается самим сервисом от имени владельца правила:
подпись проверяется тем же общим ключом JWT_SECRET, что и у остальных сервисов."""
from datetime import datetime, timedelta, timezone

import httpx
import jwt

from app.config import settings


class ForecastError(Exception):
    pass


def make_service_token(user_id: int) -> str:
    payload = {"sub": str(user_id), "exp": datetime.now(timezone.utc) + timedelta(minutes=5)}
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def run_forecast(user_id: int, server_id: int, metric: str) -> dict:
    """Запускает POST /api/forecast/run и возвращает ответ (id, model, points, ...)."""
    body = {
        "server_id": server_id,
        "metric": metric,
        "horizon": settings.ALERT_HORIZON_STEPS,
        "step_minutes": settings.ALERT_STEP_MINUTES,
        "model": "auto",
    }
    try:
        resp = httpx.post(
            f"{settings.FORECAST_URL}/api/forecast/run", json=body,
            headers={"Authorization": f"Bearer {make_service_token(user_id)}"}, timeout=120,
        )
    except httpx.HTTPError as exc:
        raise ForecastError(f"forecast_service недоступен: {exc}") from exc
    if resp.status_code != 201:
        detail = resp.json().get("detail", resp.text) if resp.headers.get("content-type", "").startswith("application/json") else resp.text
        raise ForecastError(f"forecast_service вернул {resp.status_code}: {detail}")
    return resp.json()
