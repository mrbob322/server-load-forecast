"""Подготовка ряда: выравнивание по сетке с постоянным шагом и заполнение пропусков."""
from __future__ import annotations

from datetime import datetime, timedelta

import numpy as np


def to_regular_grid(rows: list[tuple[datetime, float]], step_minutes: int):
    """Строит ряд с постоянным шагом из строк (ts, value), уже агрегированных по step_minutes.

    Пропущенные узлы сетки заполняются линейной интерполяцией.
    Возвращает (timestamps, values, filled), где filled — число заполненных пропусков.
    """
    if not rows:
        raise ValueError("Нет данных для построения ряда")
    rows = sorted(rows, key=lambda r: r[0])
    step = timedelta(minutes=step_minutes)
    t0 = rows[0][0]
    n = int((rows[-1][0] - t0) / step) + 1
    values = np.full(n, np.nan)
    for ts, v in rows:
        values[int(round((ts - t0) / step))] = v
    missing = np.isnan(values)
    filled = int(missing.sum())
    if filled:
        idx = np.arange(n)
        values[missing] = np.interp(idx[missing], idx[~missing], values[~missing])
    timestamps = [t0 + i * step for i in range(n)]
    return timestamps, values, filled
