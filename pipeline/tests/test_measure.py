"""The scorer itself, on cases small enough to check by hand."""

from datetime import date

import numpy as np
import polars as pl
import pytest

from wys.measure import (
    calibration,
    false_alarms,
    first_alarms,
    in_use,
    in_use_interval,
    interval,
    threshold_for,
)

MINUTE = 60_000


def table(cases):
    """(id, pump, opened minute, score at 0 s, score at 5 s), one coin."""
    rows, scores = [], []
    for name, pump, minute, *pair in cases:
        for elapsed, score in zip((0, 5), pair, strict=True):
            rows.append(
                {
                    "id": name,
                    "symbol": "NAV",
                    "day": date(2020, 1, 1 + int(name[1:])),
                    "opened_ms": minute * MINUTE,
                    "pump": pump,
                    "elapsed": elapsed,
                }
            )
            scores.append(score)
    return pl.DataFrame(rows), np.array(scores)


CASES = [
    ("p1", True, 0, 0.2, 0.9),
    ("p2", True, 5000, 0.1, 0.3),
    ("o3", False, 9000, 0.8, 0.1),
    ("o4", False, 9010, 0.7, 0.7),  # ten minutes later: the same false alarm
    ("o5", False, 9900, 0.0, 0.65),
]
STUDIED = pl.DataFrame(
    {
        "symbol": ["NAV"] * 7,
        "day": [date(2020, 1, d) for d in (2, 3, 4, 5, 6, 20, 21)],
        "gain": [0.5, 0.01, None, None, None, None, 0.2],
    }
)


def test_alarm_is_the_first_crossing():
    rows, scores = table(CASES)
    found = first_alarms(rows, scores, 0.6)
    assert dict(zip(found["id"], found["elapsed"], strict=True)) == {
        "o3": 0,
        "o4": 0,
        "p1": 5,
        "o5": 5,
    }
    assert false_alarms(found) == 2


def test_a_pump_without_an_opening_counts_as_missed():
    rows, scores = table(CASES)
    result = in_use(rows, STUDIED, scores, 0.6)
    assert result["caught_of_announced"] == pytest.approx(1 / 3)
    assert result["caught_of_moved"] == pytest.approx(1 / 2)
    assert result["false_per_100_days"] == pytest.approx(50)
    assert result["median_seconds"] == 6  # a second is known once it is over
    assert result["caught_in_5s"] == 0  # and the one that begins at 5 s, at 6 s


def test_threshold_respects_the_budget():
    rows, scores = table(CASES)
    threshold = threshold_for(rows, STUDIED, scores, per_100_days=25)
    assert in_use(rows, STUDIED, scores, threshold)["false_per_100_days"] <= 25
    assert threshold == pytest.approx(0.7)


def test_interval_surrounds_a_perfect_and_a_useless_score():
    rng = np.random.default_rng(0)
    truth, days = rng.integers(0, 2, 400), rng.integers(0, 80, 400)

    def hit(t, s):
        return float(np.mean(t == s))

    assert interval(hit, truth, truth, days) == (1.0, 1.0)
    low, high = interval(hit, truth, rng.integers(0, 2, 400), days)
    assert low < 0.5 < high


def test_calibration_compares_said_with_happened():
    truth = np.array([0, 0, 1, 1, 1])
    low, middle, _, high = calibration(truth, np.array([0.05, 0.05, 0.3, 0.95, 1.0]))
    assert (low["cases"], low["was"]) == (2, 0.0)
    assert (middle["said"], middle["was"]) == (pytest.approx(0.3), 1.0)
    assert (high["cases"], high["was"]) == (2, 1.0)


def test_the_interval_of_the_shares_surrounds_them():
    rows, scores = table(CASES)
    point = in_use(rows, STUDIED, scores, 0.6)
    spread = in_use_interval(rows, STUDIED, scores, 0.6)
    for key, (low, high) in spread.items():
        assert low <= point[key] <= high and low < high
