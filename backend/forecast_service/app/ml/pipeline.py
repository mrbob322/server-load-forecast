"""Конвейер прогнозирования: проверка ряда -> сравнение моделей на отложенной выборке -> итоговый прогноз.

Валидация — по времени (без перемешивания): последние `horizon` точек ряда
откладываются как тестовая выборка, модель обучается на остальных.
Чтобы оценка не зависела от одного окна (например, окна, целиком попавшего на выходные),
проверку можно повторить на нескольких окнах, сдвинутых назад на один сезон («скользящее начало»),
и усреднить метрики. Лучшая модель выбирается по среднему RMSE.
Итоговая модель переобучается на всём ряду.
"""
from __future__ import annotations

import numpy as np

from app.ml.metrics import evaluate
from app.ml.models import MODELS

Z_95 = 1.96  # коэффициент для 95% доверительной полосы при нормальных ошибках


def min_points(season: int, horizon: int) -> int:
    """Минимальная длина ряда: два сезона на обучение (для Хольта-Винтерса) + отложенная часть."""
    return 2 * season + horizon


def default_season(step_minutes: int, n_points: int, horizon: int) -> int:
    """Длина сезона по умолчанию, в отсчётах.

    Неделя, если в ряду хватает данных (две недели на обучение + горизонт), иначе сутки.
    Эксперимент (docs/evaluation.md) показал: недельный сезон снижает RMSE режима auto на 25-40 % на
    горизонтах 24-168 ч, потому что учитывает спад нагрузки в выходные.
    """
    day = 1440 // step_minutes
    week = 7 * day
    return week if n_points >= min_points(week, horizon) else day


def window_ends(n: int, season: int, horizon: int, windows: int = 1) -> list[int]:
    """Концы тестовых окон (индексы в ряду длины n), от самого свежего к самому раннему.

    Окна сдвинуты на один сезон. Число окон уменьшается, если ряд слишком короткий:
    на самом раннем окне ещё должно хватать данных на два сезона обучения.
    """
    fits = (n - min_points(season, horizon)) // season + 1
    k = max(1, min(windows, fits))
    return [n - i * season for i in range(k)]


def backtest(y: np.ndarray, model_name: str, season: int, horizon: int, end: int | None = None) -> dict:
    """Метрики одной модели на одном окне: тест — y[end-horizon:end], обучение — всё до него."""
    end = len(y) if end is None else end
    train, test = y[: end - horizon], y[end - horizon: end]
    model = MODELS[model_name](season=season).fit(train)
    return evaluate(test, model.predict(horizon))


def compare_models(y: np.ndarray, season: int, horizon: int, names: list[str] | None = None,
                   windows: int = 1) -> list[dict]:
    """Метрики всех моделей на отложенной выборке, лучшая (по RMSE) — первая.

    При windows > 1 метрики усредняются по нескольким окнам (см. window_ends).
    """
    if len(y) < min_points(season, horizon):
        raise ValueError(
            f"Мало данных: нужно минимум {min_points(season, horizon)} точек "
            f"(2 сезона + горизонт), есть {len(y)}"
        )
    ends = window_ends(len(y), season, horizon, windows)
    results = []
    for name in names or list(MODELS):
        try:
            per_window = [backtest(y, name, season, horizon, end) for end in ends]
            mean = {k: float(np.mean([m[k] for m in per_window])) for k in ("mae", "rmse")}
            mapes = [m["mape"] for m in per_window if m["mape"] is not None]
            mean["mape"] = float(np.mean(mapes)) if mapes else None
            results.append({"model": name, **mean})
        except ValueError as exc:  # например, ряд слишком короткий для конкретной модели
            results.append({"model": name, "error": str(exc)})
    ok = sorted((r for r in results if "error" not in r), key=lambda r: r["rmse"])
    return ok + [r for r in results if "error" in r]


def run_forecast(y, model: str, season: int, horizon: int, lower: float | None = 0.0,
                 upper: float | None = None, windows: int = 1) -> dict:
    """Возвращает {model, metrics, predictions, lower, upper, candidates}.

    model='auto' — выбрать лучшую из всех моделей по RMSE на отложенной выборке.
    lower/upper — физические границы метрики (для процентов: 0 и 100).
    windows — на скольких окнах оценивать модели (1 — одно последнее окно).
    """
    y = np.asarray(y, dtype=float)
    if model == "auto":
        candidates = compare_models(y, season, horizon, windows=windows)
        if not candidates or "error" in candidates[0]:
            raise ValueError("Ни одну модель не удалось обучить на этом ряду")
        best = candidates[0]
        chosen = best["model"]
    else:
        if model not in MODELS:
            raise ValueError(f"Неизвестная модель: {model}")
        candidates = compare_models(y, season, horizon, [model], windows=windows)
        if "error" in candidates[0]:
            raise ValueError(candidates[0]["error"])
        best = candidates[0]
        chosen = model

    final = MODELS[chosen](season=season).fit(y)
    pred = np.clip(final.predict(horizon), lower, upper)
    half_width = Z_95 * best["rmse"]
    return {
        "model": chosen,
        "metrics": {k: best[k] for k in ("mae", "rmse", "mape")},
        "predictions": pred,
        "lower": np.clip(pred - half_width, lower, upper),
        "upper": np.clip(pred + half_width, lower, upper),
        "candidates": candidates,
    }
