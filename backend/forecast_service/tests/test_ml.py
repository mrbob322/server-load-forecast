"""Модульные тесты ML-части (без БД и FastAPI). Запуск из папки forecast_service:

    python -m unittest discover -s tests -v
"""
import sys
import unittest
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.ml import metrics, pipeline  # noqa: E402
from app.ml.models import MODELS, HoltWinters, MovingAverage, SeasonalAR, SeasonalNaive  # noqa: E402
from app.ml.series import to_regular_grid  # noqa: E402
from app.ml.synthetic import generate_server  # noqa: E402


def sine_series(n=24 * 20, season=24, level=50.0, amp=10.0):
    t = np.arange(n)
    return level + amp * np.sin(2 * np.pi * t / season)


class MetricsTest(unittest.TestCase):
    def test_zero_error(self):
        y = [1.0, 2.0, 3.0]
        self.assertEqual(metrics.mae(y, y), 0.0)
        self.assertEqual(metrics.rmse(y, y), 0.0)
        self.assertEqual(metrics.mape(y, y), 0.0)

    def test_known_values(self):
        self.assertAlmostEqual(metrics.mae([10, 20], [12, 18]), 2.0)
        self.assertAlmostEqual(metrics.rmse([10, 20], [13, 16]), np.sqrt((9 + 16) / 2))
        self.assertAlmostEqual(metrics.mape([100, 200], [110, 180]), 10.0)

    def test_mape_skips_zero_actuals(self):
        self.assertAlmostEqual(metrics.mape([0, 100], [5, 90]), 10.0)


class ModelsTest(unittest.TestCase):
    def test_seasonal_naive_repeats_last_season(self):
        y = sine_series(24 * 3)
        pred = SeasonalNaive(season=24).fit(y).predict(48)
        np.testing.assert_allclose(pred[:24], y[-24:])
        np.testing.assert_allclose(pred[24:], y[-24:])

    def test_moving_average_is_flat(self):
        pred = MovingAverage(season=4).fit([1, 2, 3, 4, 10, 10, 10, 10]).predict(5)
        np.testing.assert_allclose(pred, 10.0)

    def test_models_recover_clean_seasonality(self):
        y = sine_series(24 * 20)
        train, test = y[:-24], y[-24:]
        for cls in (SeasonalNaive, HoltWinters, SeasonalAR):
            pred = cls(season=24).fit(train).predict(24)
            self.assertLess(metrics.rmse(test, pred), 1.0, msg=cls.__name__)

    def test_predict_length(self):
        y = sine_series(24 * 10)
        for name, cls in MODELS.items():
            self.assertEqual(len(cls(season=24).fit(y).predict(37)), 37, msg=name)

    def test_too_short_series_raises(self):
        with self.assertRaises(ValueError):
            HoltWinters(season=24).fit(np.arange(30, dtype=float))
        with self.assertRaises(ValueError):
            SeasonalNaive(season=24).fit(np.arange(10, dtype=float))


class SeriesTest(unittest.TestCase):
    def test_gaps_are_interpolated(self):
        t0 = datetime(2026, 10, 1)
        rows = [(t0, 10.0), (t0 + timedelta(hours=1), 20.0), (t0 + timedelta(hours=4), 50.0)]
        ts, values, filled = to_regular_grid(rows, 60)
        self.assertEqual(len(ts), 5)
        self.assertEqual(filled, 2)
        np.testing.assert_allclose(values, [10, 20, 30, 40, 50])

    def test_empty_raises(self):
        with self.assertRaises(ValueError):
            to_regular_grid([], 60)


class PipelineTest(unittest.TestCase):
    def setUp(self):
        _, series = generate_server("web", days=30, seed=1)
        self.y = series["cpu_percent"]

    def test_auto_picks_best_rmse_and_beats_moving_average(self):
        res = pipeline.run_forecast(self.y, "auto", season=24, horizon=24, upper=100.0)
        ok = [c for c in res["candidates"] if "error" not in c]
        self.assertEqual(res["model"], ok[0]["model"])
        self.assertEqual(ok, sorted(ok, key=lambda c: c["rmse"]))
        ma = next(c for c in ok if c["model"] == "moving_average")
        self.assertLess(res["metrics"]["rmse"], ma["rmse"])

    def test_forecast_shape_and_bounds(self):
        res = pipeline.run_forecast(self.y, "holt_winters", season=24, horizon=48, upper=100.0)
        self.assertEqual(len(res["predictions"]), 48)
        self.assertTrue(np.all(res["lower"] <= res["predictions"]))
        self.assertTrue(np.all(res["predictions"] <= res["upper"]))
        self.assertTrue(np.all((res["lower"] >= 0) & (res["upper"] <= 100)))

    def test_not_enough_data(self):
        with self.assertRaises(ValueError):
            pipeline.run_forecast(self.y[:60], "auto", season=24, horizon=24)

    def test_unknown_model(self):
        with self.assertRaises(ValueError):
            pipeline.run_forecast(self.y, "prophet", season=24, horizon=24)


class SyntheticTest(unittest.TestCase):
    def test_reproducible_and_in_range(self):
        a = generate_server("web", days=7, seed=5)[1]["cpu_percent"]
        b = generate_server("web", days=7, seed=5)[1]["cpu_percent"]
        np.testing.assert_array_equal(a, b)
        self.assertTrue(a.min() >= 0 and a.max() <= 100)
        self.assertEqual(len(a), 7 * 24)


if __name__ == "__main__":
    unittest.main()
