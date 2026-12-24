"""Модели прогнозирования временных рядов нагрузки (только numpy/scipy).

Все модели имеют единый интерфейс: fit(y) -> self, predict(h) -> np.ndarray.
y — одномерный ряд с равным шагом (например, почасовая загрузка CPU, %).
season — длина сезонного периода в отсчётах (для почасового ряда: 24 — сутки, 168 — неделя).
"""
from __future__ import annotations

import numpy as np
from scipy.optimize import minimize


class SeasonalNaive:
    """Прогноз = значение с тем же положением в прошлом сезоне. Базовая модель для сравнения."""

    name = "seasonal_naive"

    def __init__(self, season: int = 24):
        self.season = season

    def fit(self, y):
        y = np.asarray(y, dtype=float)
        if len(y) < self.season:
            raise ValueError("Ряд короче одного сезона")
        self._last = y[-self.season:]
        return self

    def predict(self, h: int):
        reps = int(np.ceil(h / self.season))
        return np.tile(self._last, reps)[:h]


class MovingAverage:
    """Прогноз = среднее последних window значений (плоский прогноз). Вторая базовая модель."""

    name = "moving_average"

    def __init__(self, season: int = 24, window: int | None = None):
        self.window = window or season

    def fit(self, y):
        y = np.asarray(y, dtype=float)
        if len(y) < self.window:
            raise ValueError("Ряд короче окна усреднения")
        self._mean = float(y[-self.window:].mean())
        return self

    def predict(self, h: int):
        return np.full(h, self._mean)


class HoltWinters:
    """Тройное экспоненциальное сглаживание (аддитивный тренд и аддитивная сезонность).

    Параметры alpha, beta, gamma подбираются минимизацией суммы квадратов
    одношаговых ошибок на обучающей части (метод L-BFGS-B).
    """

    name = "holt_winters"

    def __init__(self, season: int = 24, trend: bool = True):
        self.season = season
        self.trend = trend

    def _run(self, y, alpha, beta, gamma, init):
        m = self.season
        level, trend, seas = init[0], init[1], init[2:].copy()
        sse = 0.0
        for t, obs in enumerate(y):
            s = seas[t % m]
            forecast = level + (trend if self.trend else 0.0) + s
            err = obs - forecast
            sse += err * err
            new_level = alpha * (obs - s) + (1 - alpha) * (level + (trend if self.trend else 0.0))
            if self.trend:
                trend = beta * (new_level - level) + (1 - beta) * trend
            seas[t % m] = gamma * (obs - new_level) + (1 - gamma) * s
            level = new_level
        return sse, level, trend, seas

    def fit(self, y):
        y = np.asarray(y, dtype=float)
        m = self.season
        if len(y) < 2 * m:
            raise ValueError("Для Хольта-Винтерса нужно минимум два сезона данных")
        first, second = y[:m], y[m:2 * m]
        level0 = first.mean()
        trend0 = (second.mean() - first.mean()) / m if self.trend else 0.0
        seas0 = first - level0
        init = np.concatenate([[level0, trend0], seas0])

        def loss(p):
            return self._run(y, p[0], p[1], p[2], init)[0]

        res = minimize(loss, x0=[0.2, 0.01, 0.1], bounds=[(0.01, 0.99), (0.0, 0.3), (0.0, 0.99)],
                       method="L-BFGS-B")
        self.alpha, self.beta, self.gamma = (float(v) for v in res.x)
        _, self._level, self._trend, self._seas = self._run(y, self.alpha, self.beta, self.gamma, init)
        self._n = len(y)
        return self

    def predict(self, h: int):
        m = self.season
        out = np.empty(h)
        for k in range(1, h + 1):
            s = self._seas[(self._n + k - 1) % m]
            out[k - 1] = self._level + (k * self._trend if self.trend else 0.0) + s
        return out


class SeasonalAR:
    """Авторегрессия на сезонных разностях: SARIMA-подобная модель вида (p,0,0)(0,1,0)_m.

    Ряд один раз дифференцируется с лагом season (убирает сезонность и медленный тренд),
    затем на разностях обучается AR(p) методом наименьших квадратов.
    Прогноз считается рекурсивно и «разворачивается» обратно к уровню исходного ряда.
    """

    name = "seasonal_ar"

    def __init__(self, season: int = 24, p: int = 3):
        self.season = season
        self.p = p

    def fit(self, y):
        y = np.asarray(y, dtype=float)
        m, p = self.season, self.p
        if len(y) < m + 5 * p + 10:
            raise ValueError("Слишком короткий ряд для SeasonalAR")
        d = y[m:] - y[:-m]
        X = np.column_stack([d[p - i - 1:len(d) - i - 1] for i in range(p)])
        X = np.column_stack([np.ones(len(X)), X])
        target = d[p:]
        coef, *_ = np.linalg.lstsq(X, target, rcond=None)
        self.coef = coef
        self._y = y
        self._d = d
        return self

    def predict(self, h: int):
        m, p = self.season, self.p
        d = list(self._d[-p:])
        y_hist = list(self._y)
        out = []
        for _ in range(h):
            lags = d[::-1][:p]
            dn = self.coef[0] + float(np.dot(self.coef[1:], lags))
            yn = y_hist[-m] + dn
            d.append(dn)
            y_hist.append(yn)
            out.append(yn)
        return np.array(out)


MODELS = {
    "seasonal_naive": SeasonalNaive,
    "moving_average": MovingAverage,
    "holt_winters": HoltWinters,
    "seasonal_ar": SeasonalAR,
}

MODEL_DESCRIPTIONS = {
    "seasonal_naive": "Базовая: повтор значений прошлого сезона",
    "moving_average": "Базовая: среднее за последний сезон (плоский прогноз)",
    "holt_winters": "Тройное экспоненциальное сглаживание (тренд + сезонность)",
    "seasonal_ar": "Авторегрессия на сезонных разностях (SARIMA-подобная)",
}
