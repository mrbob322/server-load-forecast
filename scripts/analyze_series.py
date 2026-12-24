"""Анализ временного ряда нагрузки и сравнение моделей прогноза (этапы 7–8 практики).

Строит графики в docs/figures/ и печатает таблицы метрик.
    pip install numpy matplotlib
    python scripts/analyze_series.py
Источник данных — синтетический ряд (backend/forecast_service/app/ml/synthetic.py).
"""
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend" / "forecast_service"))
from app.ml import pipeline  # noqa: E402
from app.ml.models import MODELS  # noqa: E402
from app.ml.synthetic import generate_server  # noqa: E402

OUT = ROOT / "docs" / "figures"
OUT.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({"figure.dpi": 130, "axes.grid": True, "grid.alpha": 0.3, "font.size": 9})

ts, series = generate_server("web", days=60, step_minutes=60, seed=100)
y = series["cpu_percent"]
x = np.array(ts)
report = {"points": int(len(y))}

# 1. Исходный ряд
fig, ax = plt.subplots(2, 1, figsize=(10, 5.5))
ax[0].plot(x, y, lw=0.7)
ax[0].set_title("Загрузка CPU сервера web-01, 60 суток, шаг 1 час")
ax[0].set_ylabel("CPU, %")
ax[1].plot(x[:24 * 7], y[:24 * 7], lw=1)
ax[1].set_title("Первая неделя: суточный цикл и спад в выходные")
ax[1].set_ylabel("CPU, %")
fig.tight_layout()
fig.savefig(OUT / "01_series.png")
plt.close(fig)

# 2. Декомпозиция: тренд — скользящее среднее за сутки, сезонность — средний профиль по часу суток
m = 24
kernel = np.ones(m) / m
trend = np.convolve(y, kernel, mode="valid")
trend_full = np.full(len(y), np.nan)
trend_full[m // 2: m // 2 + len(trend)] = trend
detr = y - np.nan_to_num(trend_full, nan=np.nanmean(trend_full))
hour_profile = np.array([detr[i::m].mean() for i in range(m)])
seasonal = np.tile(hour_profile, len(y) // m + 1)[: len(y)]
resid = y - np.nan_to_num(trend_full, nan=np.nanmean(trend_full)) - seasonal
fig, ax = plt.subplots(4, 1, figsize=(10, 7), sharex=True)
for a, data, title in zip(ax, [y, trend_full, seasonal, resid],
                          ["Ряд", "Тренд + недельный цикл (скольз. среднее 24 ч)", "Суточная сезонность", "Остаток"]):
    a.plot(x, data, lw=0.7)
    a.set_ylabel(title, fontsize=8)
fig.tight_layout()
fig.savefig(OUT / "02_decomposition.png")
plt.close(fig)
# Наклон тренда: линейная регрессия по средним за сутки только по будням
# (иначе спад в выходные искажает оценку роста)
day_idx = [i for i in range(0, len(y) - 23, 24) if ts[i].weekday() < 5]
day_means = [y[i:i + 24].mean() for i in day_idx]
report["trend_growth_per_day"] = float(np.polyfit([i / 24 for i in day_idx], day_means, 1)[0])
report["daily_amplitude"] = float(hour_profile.max() - hour_profile.min())
report["peak_hour"] = int(hour_profile.argmax())
report["weekend_mean"] = float(np.mean([v for t, v in zip(ts, y) if t.weekday() >= 5]))
report["weekday_mean"] = float(np.mean([v for t, v in zip(ts, y) if t.weekday() < 5]))

# 3. Автокорреляция
yc = y - y.mean()
acf = np.array([np.dot(yc[: len(yc) - k], yc[k:]) for k in range(200)]) / np.dot(yc, yc)
fig, ax = plt.subplots(figsize=(10, 3.5))
ax.bar(range(len(acf)), acf, width=0.8)
ax.axhline(2 / np.sqrt(len(y)), color="r", ls="--", lw=0.8)
ax.set_title("Автокорреляционная функция (пики на лагах 24, 48, ... — суточная сезонность; 168 — недельная)")
ax.set_xlabel("лаг, часов")
fig.tight_layout()
fig.savefig(OUT / "03_acf.png")
plt.close(fig)
report["acf_lag24"] = float(acf[24])
report["acf_lag12"] = float(acf[12])
report["acf_lag168"] = float(acf[168]) if len(acf) > 168 else None

# 4. Сравнение моделей на горизонтах 24 и 72 часа (последние h точек — тест), сезон 24
rows = []
for h in (24, 72):
    for r in pipeline.compare_models(y, 24, h):
        rows.append({"horizon": h, "season": 24, **r})
# и недельный сезон для горизонта 72
for r in pipeline.compare_models(y, 168, 72, ["seasonal_naive", "holt_winters", "seasonal_ar"]):
    rows.append({"horizon": 72, "season": 168, **r})
report["comparison"] = rows

# 5. График прогноза: последние 3 суток, горизонт 72, сезон 24
h = 72
train, test = y[:-h], y[-h:]
fig, ax = plt.subplots(figsize=(10, 4.5))
ax.plot(x[-h - 72:-h], train[-72:], color="gray", lw=1, label="история")
ax.plot(x[-h:], test, color="black", lw=1.6, label="факт")
for name, cls in MODELS.items():
    pred = cls(season=24).fit(train).predict(h)
    ax.plot(x[-h:], pred, lw=1, label=name)
ax.set_title("Прогноз CPU на 72 часа вперёд: факт и четыре модели")
ax.set_ylabel("CPU, %")
ax.legend(ncol=3, fontsize=8)
fig.tight_layout()
fig.savefig(OUT / "04_forecast_models.png")
plt.close(fig)

(OUT / "analysis_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({k: v for k, v in report.items() if k != "comparison"}, ensure_ascii=False, indent=2))
print(f"\n{'h':>3} {'season':>6} {'model':<15} {'MAE':>6} {'RMSE':>6} {'MAPE,%':>7}")
for r in rows:
    if "error" in r:
        print(f"{r['horizon']:>3} {r['season']:>6} {r['model']:<15} ошибка: {r['error']}")
    else:
        print(f"{r['horizon']:>3} {r['season']:>6} {r['model']:<15} {r['mae']:6.2f} {r['rmse']:6.2f} {r['mape']:7.1f}")
