"""Calculate countdowns for upcoming departures."""

from __future__ import annotations

from datetime import datetime
from math import ceil
from typing import Any


def departure_minutes(trains: list[dict[str, Any]], now: datetime) -> list[int]:
    """Return rounded-up minutes for departures that have not passed."""
    result = []
    for train in trains:
        departure = datetime.fromisoformat(train["start_full"])
        seconds = departure.timestamp() - now.timestamp()
        if seconds >= 0:
            result.append(ceil(seconds / 60))
    return result


def countdown_color(minutes: int | None, thresholds: dict[str, float]) -> str:
    """Return the countdown color or an explicit configuration error."""
    red = thresholds.get("red_until")
    yellow = thresholds.get("yellow_until")
    green = thresholds.get("green_until")
    if red is None or yellow is None or green is None or not red <= yellow <= green:
        return "configuration_error"
    if minutes is None:
        return "unknown"
    if minutes <= red:
        return "red"
    if minutes <= yellow:
        return "yellow"
    if minutes <= green:
        return "green"
    return "gray"
