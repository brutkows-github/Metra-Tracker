"""Tests for countdown and color behavior."""

import importlib.util
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

path = Path(__file__).parents[1] / "custom_components/metra_tracker/countdown.py"
spec = importlib.util.spec_from_file_location("metra_countdown", path)
countdown = importlib.util.module_from_spec(spec)
spec.loader.exec_module(countdown)


class CountdownTests(unittest.TestCase):
    def test_rounding_and_expired_trains(self):
        now = datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc)
        trains = [
            {"start_full": (now + timedelta(seconds=seconds)).isoformat()}
            for seconds in (-1, 0, 1, 60, 61, 1381)
        ]
        self.assertEqual(countdown.departure_minutes(trains, now), [0, 1, 1, 2, 24])
        self.assertEqual(countdown.departure_minutes([], now), [])

    def test_offsets_are_compared_as_instants(self):
        now = datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc)
        trains = [{"start_full": "2026-11-30T06:23:00-06:00"}]
        self.assertEqual(countdown.departure_minutes(trains, now), [23])

    def test_colors_at_boundaries(self):
        thresholds = {"red_until": 15, "yellow_until": 18, "green_until": 23}
        for minutes, expected in (
            (0, "red"), (15, "red"), (16, "yellow"), (18, "yellow"),
            (19, "green"), (23, "green"), (24, "gray"), (None, "unknown"),
        ):
            with self.subTest(minutes=minutes):
                self.assertEqual(countdown.countdown_color(minutes, thresholds), expected)

    def test_missing_and_misordered_thresholds(self):
        self.assertEqual(countdown.countdown_color(10, {}), "configuration_error")
        self.assertEqual(
            countdown.countdown_color(10, {"red_until": 19, "yellow_until": 18, "green_until": 23}),
            "configuration_error",
        )
        self.assertEqual(
            countdown.countdown_color(None, {"red_until": 15, "yellow_until": 24, "green_until": 23}),
            "configuration_error",
        )


if __name__ == "__main__":
    unittest.main()
