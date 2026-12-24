"""The rivals get a fair game: the same past, the same dates and the same budgets as the model."""

from datetime import timedelta

import numpy as np
import polars as pl
import pytest

from wys.learn import STEPS
from wys.rivals import CLOCK, SLICE, SLICES, best_alone, published_signals
from wys.signals import Flow
from wys.study import BUDGETS, CHOSEN, Development

SIZE = SLICE * SLICES + 200
SECOND = SIZE - 135


def signals(after: float, start_ms: int = 0) -> dict[str, float]:
    rng = np.random.default_rng(3)
    fields = {name: rng.exponential(1, SIZE) for name in Flow.__slots__}
    for values in fields.values():
        values[SECOND + 1 :] = after
    return published_signals(Flow(**fields), SECOND, start_ms)


def test_the_published_signals_do_not_see_what_comes_after():
    assert signals(1.0) == signals(1e9)
    assert len(signals(1.0)) == 12 + len(CLOCK)
    assert np.isfinite(list(signals(1.0).values())).all()


def test_the_clock_of_the_published_signals_is_the_one_of_the_last_slice():
    six_in_the_morning = 6 * 3600
    start = (six_in_the_morning - (SECOND + 1 - SLICE)) * 1000
    told = signals(1.0, start + 86_400_000 * 3)
    assert (told["hour_sin"], told["minute_cos"]) == (pytest.approx(1), pytest.approx(1))


def development() -> Development:
    """Forty pumps and 400 ordinary rises. `good` tells them apart when it is low."""
    rng = np.random.default_rng(1)
    rows, studied = [], []
    for i in range(440):
        pump, day = i < 40, STEPS[0] + timedelta(days=i)
        rows.append(
            {
                "id": f"c{i}",
                "symbol": "NAV",
                "day": day,
                "source": "",
                "opened_ms": i * 86_400_000,
                "pump": pump,
                "rule": 0.0,
                "from_half_hour": 0.0,
                "elapsed": 0,
                "good": rng.normal(-3 if pump else 3),
                "noise": rng.normal(),
            }
        )
        studied.append({"symbol": "NAV", "day": day, "gain": 0.3 if pump else None})
    table = pl.DataFrame(rows)
    return Development(
        table, pl.DataFrame(studied), {CHOSEN: np.zeros(table.height)}, dict(BUDGETS), None
    )


def test_the_best_single_signal_is_found_in_the_direction_that_works():
    best = best_alone(development())
    assert set(best) == set(BUDGETS)
    for signal, sign, _ in best.values():
        assert (signal, sign) == ("good", -1)


def test_rises_that_the_model_never_judged_do_not_choose_the_rival():
    """The first months only train the model, so they cannot help its rivals either."""
    dev = development()
    days, pump = dev.rows["day"].to_numpy(), dev.rows["pump"].to_numpy()
    early = days < np.datetime64(STEPS[0] + timedelta(days=30))
    dev.rows = dev.rows.with_columns(
        good=np.where(pump & ~early, -9.0, 0.0),  # finds only the ten late pumps
        noise=np.where(pump & early, 9.0, 0.0),  # finds only the thirty early ones
    )
    assert best_alone(dev)["careful"][0] == "noise"
    dev.scores[CHOSEN] = np.where(early, np.nan, 0.0)
    assert best_alone(dev)["careful"][0] == "good"
