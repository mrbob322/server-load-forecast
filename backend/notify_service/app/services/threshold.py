"""Чистая логика проверки порога (без БД и сети — проверяется модульными тестами)."""
from datetime import datetime


def first_exceeding(points: list[dict], threshold: float) -> dict | None:
    """Первая точка прогноза, где значение строго выше порога.

    points — список {"ts": "2026-12-01T10:00:00", "value": 83.4, ...}, упорядоченный по времени.
    Возвращает {"ts": datetime, "value": float} или None.
    """
    for p in points:
        if p["value"] > threshold:
            return {"ts": datetime.fromisoformat(p["ts"]).replace(tzinfo=None), "value": float(p["value"])}
    return None
