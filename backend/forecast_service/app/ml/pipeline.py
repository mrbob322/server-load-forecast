"""Конвейер прогнозирования: проверка ряда -> сравнение моделей на отложенной выборке -> итоговый прогноз.

Валидация — по времени (без перемешивания): последние `horizon` точек ряда
откладываются как тестовая выборка, модель обучается на остальных.
Лучшая модель выбирается по RMSE. Итоговая модель переобучается на всём ряду.
"""
from __future__ import annotations

import numpy as np

from app.ml.metrics import evaluate
from app.ml.models import MODELS

Z_95 = 1.96  # коэффициент для 95% доверительной полосы при нормальных ошибках


def min_points(season: int, horizon: int) -> int:
    """Минимальная длина ряда: два сезона на обучение (для Хольта-Винтерса) + отложенная часть."""
    return 2 * season + horizon


def backtest(y: np.ndarray, model_name: str, season: int, horizon: int) -> dict:
    train, test = y[:-horizon], y[-horizon:]
    model = MODELS[model_name](season=season).fit(train)
    return evaluate(test, model.predict(horizon))


def compare_models(y: np.ndarray, season: int, horizon: int, names: list[str] | None = None) -> list[dict]:
    """Метрики всех моделей на отложенной выборке, лучшая (по RMSE) — первая."""
    if len(y) < min_points(season, horizon):
        raise ValueError(
            f"Мало данных: нужно минимум {min_points(season, horizon)} точек "
            f"(2 сезона + горизонт), есть {len(y)}"
        )
    results = []
    for name in names or list(MODELS):
        try:
            results.append({"model": name, **backtest(y, name, season, horizon)})
        except ValueError as exc:  # например, ряд слишком короткий для конкретной модели
            results.append({"model": name, "error": str(exc)})
    ok = sorted((r for r in results if "error" not in r), key=lambda r: r["rmse"])
    return ok + [r for r in results if "error" in r]


def run_forecast(y, model: str, season: int, horizon: int, lower: float | None = 0.0,
                 upper: float | None = None) -> dict:
    """Возвращает {model, metrics, predictions, lower, upper, candidates}.

    model='auto' — выбрать лучшую из всех моделей по RMSE на отложенной выборке.
    lower/upper — физические границы метрики (для процентов: 0 и 100).
    """
    y = np.asarray(y, dtype=float)
    if model == "auto":
        candidates = compare_models(y, season, horizon)
        if not candidates or "error" in candidates[0]:
            raise ValueError("Ни одну модель не удалось обучить на этом ряду")
        best = candidates[0]
        chosen = best["model"]
    else:
        if model not in MODELS:
            raise ValueError(f"Неизвестная модель: {model}")
        candidates = compare_models(y, season, horizon, [model])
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
