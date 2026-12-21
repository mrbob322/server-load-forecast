"""Модульные тесты логики порогов (без БД, сети и Celery). Запуск из папки notify_service:

    python -m unittest discover -s tests -v
"""
import sys
import unittest
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app" / "services"))

from threshold import first_exceeding  # noqa: E402

POINTS = [
    {"ts": "2026-12-01T10:00:00", "value": 60.0},
    {"ts": "2026-12-01T11:00:00", "value": 79.9},
    {"ts": "2026-12-01T12:00:00", "value": 83.4},
    {"ts": "2026-12-01T13:00:00", "value": 91.0},
]


class FirstExceedingTest(unittest.TestCase):
    def test_returns_first_point_above_threshold(self):
        hit = first_exceeding(POINTS, 80)
        self.assertEqual(hit["ts"], datetime(2026, 12, 1, 12))
        self.assertEqual(hit["value"], 83.4)

    def test_none_when_below(self):
        self.assertIsNone(first_exceeding(POINTS, 95))

    def test_value_equal_to_threshold_is_not_exceeding(self):
        self.assertIsNone(first_exceeding([{"ts": "2026-12-01T10:00:00", "value": 80.0}], 80))

    def test_empty_forecast(self):
        self.assertIsNone(first_exceeding([], 50))

    def test_timezone_suffix_is_dropped(self):
        hit = first_exceeding([{"ts": "2026-12-01T10:00:00+00:00", "value": 99}], 50)
        self.assertIsNone(hit["ts"].tzinfo)


if __name__ == "__main__":
    unittest.main()
