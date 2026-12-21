"""Генератор синтетических рядов нагрузки сервера (для разработки, тестов и демонстрации).

Ряд = базовый уровень + суточная сезонность + выходные + медленный тренд + шум + редкие всплески.
Реальные данные загружаются тем же способом: POST /api/servers/{id}/metrics.
"""
from __future__ import annotations

from datetime import datetime, timedelta

import numpy as np

PROFILES = {
    # Веб-сервер: дневной пик, тихие выходные, медленный рост нагрузки
    "web": dict(base=35, amplitude=18, peak_hour=14, weekend_drop=10, trend_per_day=0.08, noise=3.0),
    # Сервер БД: ровнее, пик в рабочее время, высокая загрузка памяти
    "db": dict(base=45, amplitude=10, peak_hour=11, weekend_drop=6, trend_per_day=0.04, noise=2.0),
    # Ночные пакетные задачи: пик около 02:00
    "batch": dict(base=25, amplitude=22, peak_hour=2, weekend_drop=0, trend_per_day=0.0, noise=3.5),
}


def _grid(days: int, step_minutes: int, start: datetime):
    n = days * 24 * 60 // step_minutes
    ts = [start + timedelta(minutes=step_minutes * i) for i in range(n)]
    hours = np.array([t.hour + t.minute / 60 for t in ts])
    weekend = np.array([t.weekday() >= 5 for t in ts])
    days_from_start = np.arange(n) * step_minutes / 1440
    return ts, hours, weekend, days_from_start


def generate_server(profile: str = "web", days: int = 60, step_minutes: int = 60, seed: int = 42,
                    start: datetime = datetime(2026, 10, 1), spikes: bool = True):
    """Возвращает (timestamps, {'cpu_percent': ..., 'ram_percent': ..., 'disk_percent': ..., 'net_mbps': ...})."""
    p = PROFILES[profile]
    rng = np.random.default_rng(seed)
    ts, hours, weekend, d = _grid(days, step_minutes, start)
    n = len(ts)

    phase = (hours - p["peak_hour"] + 6) / 24 * 2 * np.pi
    daily = p["amplitude"] * np.sin(phase) + 0.33 * p["amplitude"] * np.sin(2 * phase)
    cpu = p["base"] + daily - p["weekend_drop"] * weekend + p["trend_per_day"] * d + rng.normal(0, p["noise"], n)
    if spikes:
        for pos in rng.choice(n, size=max(1, n // 400), replace=False):
            cpu[pos:pos + 3] += rng.uniform(15, 30)

    ram = (55 if profile != "db" else 70) + 0.3 * daily + 0.05 * d + rng.normal(0, 1.0, n)
    disk = 40 + 0.15 * d + rng.normal(0, 0.05, n)
    net = np.maximum(0, 120 + 4 * daily - 25 * weekend + rng.normal(0, 10, n))

    series = {
        "cpu_percent": np.clip(cpu, 0, 100),
        "ram_percent": np.clip(ram, 0, 100),
        "disk_percent": np.clip(disk, 0, 100),
        "net_mbps": net,
    }
    return ts, series
