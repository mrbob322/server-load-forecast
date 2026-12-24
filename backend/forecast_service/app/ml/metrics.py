"""Метрики качества прогноза."""
import numpy as np


def mae(y_true, y_pred) -> float:
    y_true, y_pred = np.asarray(y_true, float), np.asarray(y_pred, float)
    return float(np.mean(np.abs(y_true - y_pred)))


def rmse(y_true, y_pred) -> float:
    y_true, y_pred = np.asarray(y_true, float), np.asarray(y_pred, float)
    return float(np.sqrt(np.mean((y_true - y_pred) ** 2)))


def mape(y_true, y_pred, eps: float = 1e-6) -> float | None:
    """Средняя абсолютная процентная ошибка, %. Нулевые факты пропускаются.

    Если все факты равны нулю (простаивающий сервер), процентную ошибку посчитать нельзя —
    возвращается None. NaN здесь нельзя: он не сериализуется в JSON и ломает ответ API.
    """
    y_true, y_pred = np.asarray(y_true, float), np.asarray(y_pred, float)
    mask = np.abs(y_true) > eps
    if not mask.any():
        return None
    return float(np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])) * 100)


def smape(y_true, y_pred) -> float:
    """Симметричная MAPE, %: 200·|y−ŷ| / (|y|+|ŷ|). Устойчивее MAPE к значениям рядом с нулём.

    Если и факт, и прогноз равны нулю, ошибка этой точки считается нулевой.
    """
    y_true, y_pred = np.asarray(y_true, float), np.asarray(y_pred, float)
    denom = np.abs(y_true) + np.abs(y_pred)
    ratio = np.divide(2 * np.abs(y_true - y_pred), denom, out=np.zeros_like(denom), where=denom > 0)
    return float(np.mean(ratio) * 100)


def evaluate(y_true, y_pred) -> dict:
    """MAE, RMSE и MAPE (MAPE может быть None, см. mape)."""
    return {"mae": mae(y_true, y_pred), "rmse": rmse(y_true, y_pred), "mape": mape(y_true, y_pred)}
