"""The second measurement, on prices simple enough to do by hand."""

import numpy as np
import pytest

from wys.market import EARLIER, LATER, explained, near_half_hour, pump_shaped
from wys.second import BUY_AFTER, SLICE, SLICES, published_signals, sold
from wys.signals import Flow
from wys.study import MAIN_MOMENT

SECONDS = np.arange(1000)


def test_selling_takes_one_second_after_the_alarm():
    price = 1.0 + SECONDS / 100
    paid = price[BUY_AFTER]
    results = sold(price, {"soon": 20, "never": None, "before": 3})
    assert results["detector, soon"] == (pytest.approx(price[22] / paid), False)
    assert results["detector, never"] == (pytest.approx(price[905] / paid), False)
    assert results["detector, before"] == (1.0, True)
    assert results["1 minute"][0] == pytest.approx(price[65] / paid)


def test_a_fall_is_noticed_after_it_happens():
    price = np.where(SECONDS < 50, 2.0, 1.0)
    price[52:] = 0.8
    assert sold(price, {})["a fall of 10%"][0] == pytest.approx(0.4)


def test_the_shape_of_a_pump_gives_back_half_of_the_climb():
    seconds = np.arange(4000)
    climb = np.clip((seconds - 1000) / 60, 0, 1)
    held = 1 + climb
    dumped = 1 + climb * np.clip(1 - (seconds - 1060) / 1200, 0.2, 1)
    assert pump_shaped(dumped, 1000)
    assert not pump_shaped(held, 1000)


def test_round_times_are_the_hour_and_the_half_hour():
    hour = 1_600_002_000_000 // 3_600_000 * 3_600_000
    near = [m for m in range(60) if near_half_hour(hour + m * 60_000)]
    assert near == [0, 1, 2, 28, 29, 30, 31, 32, 58, 59]


def test_only_a_nearby_announcement_of_the_same_coin_explains_an_alarm():
    opened = 50_000_000
    assert explained("NAV", opened, [("NAV", opened - EARLIER)])
    assert explained("NAV", opened, [("NAV", opened + LATER)])
    assert not explained("NAV", opened, [("NAV", opened + LATER + 1), ("VIB", opened)])


def test_the_published_signals_do_not_see_what_comes_after():
    size = SLICE * SLICES + 200
    opening = size - 150

    def signals(after: float) -> dict[str, float]:
        rng = np.random.default_rng(3)
        fields = {name: rng.exponential(1, size) for name in Flow.__slots__}
        for values in fields.values():
            values[opening + MAIN_MOMENT + 1 :] = after
        return published_signals(Flow(**fields), opening)

    assert signals(1.0) == signals(1e9)
    assert len(signals(1.0)) == 12 and np.isfinite(list(signals(1.0).values())).all()
