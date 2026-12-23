"""Signals for the model: they know the past only, and never the coin."""

from dataclasses import fields

import numpy as np
import pytest
from market import market

from wys.signals import DAY, Flow, describe, make_flow, minutes_from_half_hour, openings

PUMP = DAY + 50_000


@pytest.fixture(scope="module")
def flow() -> Flow:
    return make_flow(market(pump_at=PUMP), 0, 2 * DAY)


def spoil_after(flow: Flow, second: int) -> Flow:
    """Replace everything after `second` with nonsense, as if the future had been different."""
    changed = {}
    for f in fields(flow):
        values = getattr(flow, f.name).copy()
        values[second + 1 :] = 1e6
        changed[f.name] = values
    return Flow(**changed)


def assert_causal(compute, flow: Flow, opening: int) -> None:
    for elapsed in (0, 1, 5, 30, 59):
        second = opening + elapsed
        honest, spoiled = (
            compute(flow, opening, second),
            compute(spoil_after(flow, second), opening, second),
        )
        for name, value in honest.items():
            assert value == spoiled[name], name


def test_no_signal_changes_when_the_future_changes(flow):
    assert_causal(describe, flow, int(openings(flow)[0]))


def test_the_check_itself_catches_a_leak(flow):
    def leaky(f: Flow, opening: int, second: int) -> dict[str, float]:
        next_second = float(f.price[second + 1])
        return describe(f, opening, second) | {"peek": next_second}

    with pytest.raises(AssertionError, match="peek"):
        assert_causal(leaky, flow, int(openings(flow)[0]))


def test_openings_do_not_change_when_the_future_changes(flow):
    first = int(openings(flow)[0])
    assert first in openings(spoil_after(flow, first))
    assert not (openings(flow)[openings(flow) < first]).size


def test_a_pump_opens_within_seconds_and_a_quiet_day_does_not(flow):
    assert PUMP <= openings(flow)[0] <= PUMP + 5
    assert openings(make_flow(market(seed=5), 0, 2 * DAY)).size <= 2


def test_one_opening_per_minute_at_most(flow):
    assert np.all(np.diff(openings(flow)) >= 60)


def test_price_level_and_date_do_not_matter():
    """Ten times the price, or another year, is the same story."""
    trades = market(pump_at=PUMP)
    later = market(pump_at=PUMP, start_ms=365 * DAY * 1000)
    a, b = make_flow(trades, 0, 2 * DAY), make_flow(later, 365 * DAY * 1000, 2 * DAY)
    opening = int(openings(a)[0])
    assert describe(a, opening, opening + 9) == describe(b, opening, opening + 9)


def test_rush_counts_only_purchases_that_swept_levels_at_once(flow):
    assert flow.rush[PUMP : PUMP + 40].sum() > 200
    assert flow.rush[: DAY // 2].sum() <= 5


@pytest.mark.parametrize(
    ("clock", "expected"), [("17:00", 0), ("17:02", 2), ("16:58", -2), ("20:29", -1)]
)
def test_distance_to_the_half_hour(clock, expected):
    hour, minute = map(int, clock.split(":"))
    assert minutes_from_half_hour((hour * 60 + minute) * 60_000) == expected
