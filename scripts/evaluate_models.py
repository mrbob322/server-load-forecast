"""Оценка качества моделей прогноза на нескольких рядах, горизонтах и окнах (этап 13).

Схема эксперимента («скользящее начало», rolling origin):
  * 6 синтетических рядов: профили web, db, batch × 2 seed, по 60 суток с шагом 1 час;
  * 7 точек начала прогноза с шагом одни сутки (покрывают все дни недели);
  * для каждого начала модели обучаются на последних 30 сутках до него (как в API при history_days=30)
    и прогнозируют на 24, 72 и 168 часов вперёд; сезон — сутки (24) или неделя (168);
  * режим auto оценивается отдельно: модель выбирается по отложенной выборке внутри обучающей части
    (на 1 окне и на 3 окнах), затем берётся её ошибка на настоящем будущем.

Запуск (из корня проекта):
    pip install numpy matplotlib
    python scripts/evaluate_models.py            # около 10-15 минут
    python scripts/evaluate_models.py --quick    # быстрая проверка: 2 ряда, 3 начала

Результаты: docs/figures/evaluation_*.png, docs/figures/evaluation_results.csv, docs/figures/evaluation_tables.md
"""
import argparse
import csv
import sys
import time
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend" / "forecast_service"))
from app.ml import pipeline  # noqa: E402
from app.ml.metrics import mae, rmse, smape  # noqa: E402
from app.ml.models import MODELS  # noqa: E402
from app.ml.synthetic import PROFILES, generate_server  # noqa: E402

OUT = ROOT / "docs" / "figures"
HORIZONS = (24, 72, 168)
SEASONS = (24, 168)
HISTORY = 720  # 30 суток при шаге 1 час
MODEL_NAMES = list(MODELS)
LABELS = {
    "seasonal_naive": "сезонный наивный",
    "moving_average": "скользящее среднее",
    "holt_winters": "Хольта-Винтерса",
    "seasonal_ar": "AR на сезонных разностях",
}
plt.rcParams.update({"figure.dpi": 130, "axes.grid": True, "grid.alpha": 0.3, "font.size": 9})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    args = ap.parse_args()
    seeds = (201,) if args.quick else (201, 202)
    profiles = ("web", "batch") if args.quick else tuple(PROFILES)
    n_origins = 3 if args.quick else 7

    OUT.mkdir(parents=True, exist_ok=True)
    rows = []          # по одному прогнозу: ряд, начало, сезон, горизонт, модель, метрики
    step_err = defaultdict(list)  # (сезон, модель) -> список векторов абсолютных ошибок по шагу (168)
    auto_rows = []     # результаты режима auto
    t0 = time.time()

    for profile in profiles:
        for seed in seeds:
            _, series = generate_server(profile, days=60, step_minutes=60, seed=seed)
            y = series["cpu_percent"]
            n = len(y)
            for k in range(n_origins):
                o = n - max(HORIZONS) - 24 * k          # начало прогноза (индекс первой прогнозируемой точки)
                train = y[max(0, o - HISTORY): o]
                for season in SEASONS:
                    preds = {name: MODELS[name](season=season).fit(train).predict(max(HORIZONS))
                             for name in MODEL_NAMES}
                    for h in HORIZONS:
                        actual = y[o: o + h]
                        for name in MODEL_NAMES:
                            p = preds[name][:h]
                            rows.append(dict(profile=profile, seed=seed, origin=k, season=season, horizon=h,
                                             model=name, mae=mae(actual, p), rmse=rmse(actual, p),
                                             smape=smape(actual, p)))
                    for name in MODEL_NAMES:
                        step_err[(season, name)].append(np.abs(y[o: o + max(HORIZONS)] - preds[name]))
                    # режим auto: выбор модели на 1 и на 3 окнах
                    for h in HORIZONS:
                        actual = y[o: o + h]
                        for w in (1, 3):
                            chosen = pipeline.compare_models(train, season, h, windows=w)[0]["model"]
                            p = preds[chosen][:h]
                            auto_rows.append(dict(profile=profile, seed=seed, origin=k, season=season,
                                                  horizon=h, windows=w, chosen=chosen,
                                                  rmse=rmse(actual, p), mae=mae(actual, p), smape=smape(actual, p)))
            print(f"{profile} seed={seed}: готово, {time.time() - t0:.0f} с", flush=True)

    # --- CSV
    with open(OUT / "evaluation_results.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    def mean(values):
        return float(np.mean(values))

    # --- таблица 1: модели по горизонтам и сезонам
    lines = ["| Горизонт, ч | Сезон, ч | Модель | MAE | RMSE | sMAPE, % | RMSE к наивному | Лучшая, % окон |",
             "|---|---|---|---|---|---|---|---|"]
    best_fixed = {}
    for season in SEASONS:
        for h in HORIZONS:
            sel = [r for r in rows if r["season"] == season and r["horizon"] == h]
            naive_rmse = mean([r["rmse"] for r in sel if r["model"] == "seasonal_naive"])
            # доля окон, где модель дала минимальный RMSE
            groups = defaultdict(dict)
            for r in sel:
                groups[(r["profile"], r["seed"], r["origin"])][r["model"]] = r["rmse"]
            wins = defaultdict(int)
            for g in groups.values():
                wins[min(g, key=g.get)] += 1
            per_model = {m: mean([r["rmse"] for r in sel if r["model"] == m]) for m in MODEL_NAMES}
            best_fixed[(season, h)] = min(per_model, key=per_model.get)
            for m in sorted(MODEL_NAMES, key=per_model.get):
                rs = [r for r in sel if r["model"] == m]
                mark = " ★" if m == best_fixed[(season, h)] else ""
                lines.append(f"| {h} | {season} | {m}{mark} | {mean([r['mae'] for r in rs]):.2f} | "
                             f"{per_model[m]:.2f} | {mean([r['smape'] for r in rs]):.1f} | "
                             f"{per_model[m] / naive_rmse:.2f} | {100 * wins[m] / len(groups):.0f} |")
    t1 = "\n".join(lines)

    # --- таблица 2: профили (сезон 168, горизонт 72)
    lines = ["| Профиль | " + " | ".join(MODEL_NAMES) + " |", "|---|" + "---|" * len(MODEL_NAMES)]
    for profile in profiles:
        cells = []
        for m in MODEL_NAMES:
            cells.append(f"{mean([r['rmse'] for r in rows if r['profile'] == profile and r['season'] == 168 and r['horizon'] == 72 and r['model'] == m]):.2f}")
        lines.append(f"| {profile} | " + " | ".join(cells) + " |")
    t2 = "\n".join(lines)

    # --- таблица 3: режим auto против фиксированных моделей и «оракула»
    lines = ["| Горизонт, ч | Сезон, ч | auto, 1 окно | auto, 3 окна | лучшая фиксированная | оракул |", "|---|---|---|---|---|---|"]
    auto_summary = {}
    for season in SEASONS:
        for h in HORIZONS:
            a1 = mean([r["rmse"] for r in auto_rows if r["season"] == season and r["horizon"] == h and r["windows"] == 1])
            a3 = mean([r["rmse"] for r in auto_rows if r["season"] == season and r["horizon"] == h and r["windows"] == 3])
            sel = [r for r in rows if r["season"] == season and r["horizon"] == h]
            bf = mean([r["rmse"] for r in sel if r["model"] == best_fixed[(season, h)]])
            groups = defaultdict(list)
            for r in sel:
                groups[(r["profile"], r["seed"], r["origin"])].append(r["rmse"])
            oracle = mean([min(v) for v in groups.values()])
            auto_summary[(season, h)] = (a1, a3, bf, oracle)
            lines.append(f"| {h} | {season} | {a1:.2f} | {a3:.2f} | {bf:.2f} ({best_fixed[(season, h)]}) | {oracle:.2f} |")
    t3 = "\n".join(lines)

    # --- таблица 4: что выбирает auto (3 окна)
    lines = ["| Сезон, ч | Горизонт, ч | " + " | ".join(MODEL_NAMES) + " |", "|---|---|" + "---|" * len(MODEL_NAMES)]
    for season in SEASONS:
        for h in HORIZONS:
            sel = [r for r in auto_rows if r["season"] == season and r["horizon"] == h and r["windows"] == 3]
            lines.append(f"| {season} | {h} | " + " | ".join(
                str(sum(1 for r in sel if r["chosen"] == m)) for m in MODEL_NAMES) + " |")
    t4 = "\n".join(lines)

    (OUT / "evaluation_tables.md").write_text(
        f"## Модели по горизонтам и сезонам\n\n{t1}\n\n## RMSE по профилям (сезон 168, горизонт 72)\n\n{t2}\n\n"
        f"## Режим auto, RMSE\n\n{t3}\n\n## Что выбирает auto при 3 окнах (число выборов)\n\n{t4}\n",
        encoding="utf-8")

    # --- рисунок 1: RMSE моделей по горизонтам (два сезона)
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), sharey=True)
    for ax, season in zip(axes, SEASONS):
        width = 0.2
        for i, m in enumerate(MODEL_NAMES):
            vals = [mean([r["rmse"] for r in rows if r["season"] == season and r["horizon"] == h and r["model"] == m])
                    for h in HORIZONS]
            ax.bar(np.arange(len(HORIZONS)) + (i - 1.5) * width, vals, width, label=LABELS[m])
        ax.set_xticks(range(len(HORIZONS)), [f"{h} ч" for h in HORIZONS])
        ax.set_title(f"Сезон {season} ч ({'сутки' if season == 24 else 'неделя'})")
        ax.set_xlabel("горизонт прогноза")
    axes[0].set_ylabel("средний RMSE, п. п. CPU")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=4, fontsize=8, frameon=False)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.savefig(OUT / "evaluation_rmse_models.png")
    plt.close(fig)

    # --- рисунок 2: auto против фиксированных
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), sharey=True)
    for ax, season in zip(axes, SEASONS):
        names = ["auto, 1 окно", "auto, 3 окна", "лучшая\nфиксированная", "оракул"]
        for i, nm in enumerate(names):
            vals = [auto_summary[(season, h)][i] for h in HORIZONS]
            ax.bar(np.arange(len(HORIZONS)) + (i - 1.5) * 0.2, vals, 0.2, label=nm.replace("\n", " "))
        ax.set_xticks(range(len(HORIZONS)), [f"{h} ч" for h in HORIZONS])
        ax.set_title(f"Сезон {season} ч")
        ax.set_xlabel("горизонт прогноза")
    axes[0].set_ylabel("средний RMSE, п. п. CPU")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=4, fontsize=8, frameon=False)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.savefig(OUT / "evaluation_auto.png")
    plt.close(fig)

    # --- рисунок 3: рост ошибки с шагом прогноза (сезон 168)
    fig, ax = plt.subplots(figsize=(10, 3.8))
    for m in MODEL_NAMES:
        err = np.array(step_err[(168, m)])
        ax.plot(np.arange(1, 169), np.sqrt((err ** 2).mean(axis=0)), label=LABELS[m], lw=1.2)
    ax.set_xlabel("шаг прогноза, ч")
    ax.set_ylabel("RMSE, п. п. CPU")
    ax.set_title("RMSE по шагу прогноза (сезон 168 ч): ошибка зависит от часа суток, а не от удаления")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(OUT / "evaluation_error_by_step.png")
    plt.close(fig)

    print(f"\nВсего за {time.time() - t0:.0f} с\n")
    print((OUT / "evaluation_tables.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
