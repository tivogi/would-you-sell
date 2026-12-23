"""The promise of the project: at every moment, the detector only knows the past."""

from dataclasses import fields

import numpy as np
import pytest

from wys.bars import Bars
from wys.detector import Features, Rule, features, first_alert

RULE = Rule(memory=60)


def pumped(seed: int = 7, size: int = 200, at: int = 120) -> Bars:
    rng = np.random.default_rng(seed)
    steps = rng.normal(0, 0.0005, size)
    steps[at : at + 10] += 0.06
    steps[at + 15 : at + 30] -= 0.03
    volume = rng.exponential(0.01, size)
    volume[at : at + 30] *= 400
    return Bars(0, 1000, np.exp(np.cumsum(steps)), volume)


def cut(bars: Bars, end: int) -> Bars:
    return Bars(bars.start_ms, bars.step_ms, bars.price[:end], bars.volume[:end])


def assert_causal(compute, bars: Bars) -> None:
    """Hide the future at many points. What was already computed must not move."""
    full = compute(bars)
    for end in range(70, bars.price.size, 7):
        seen = compute(cut(bars, end))
        for field in fields(full):
            np.testing.assert_array_equal(
                getattr(seen, field.name), getattr(full, field.name)[:end], err_msg=field.name
            )


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_features_do_not_change_when_the_future_is_hidden(seed):
    assert_causal(lambda b: features(b, RULE), pumped(seed))


def centered_volume(bars: Bars) -> Features:
    """A mistake that is easy to make: a moving window centred on now, not ending now."""
    honest = features(bars, RULE)
    leaky = np.convolve(bars.volume, np.ones(5) / 5, mode="same")
    return Features(honest.rise, honest.rise_z, leaky)


def whole_day_scale(bars: Bars) -> Features:
    """Another one: scaling with the average of the full series."""
    honest = features(bars, RULE)
    return Features(honest.rise, honest.rise_z, bars.volume / bars.volume.mean())


@pytest.mark.parametrize("cheat", [centered_volume, whole_day_scale])
def test_the_check_itself_catches_a_leak(cheat):
    with pytest.raises(AssertionError, match="volume_z"):
        assert_causal(cheat, pumped())


def test_alert_time_does_not_change_when_the_future_is_hidden():
    bars = pumped()
    alert = first_alert(bars, RULE)
    assert alert is not None and 120 <= alert <= 126
    assert first_alert(cut(bars, alert + 1), RULE) == alert
    assert first_alert(cut(bars, alert), RULE) is None


def test_quiet_market_stays_quiet():
    rng = np.random.default_rng(3)
    price = np.exp(np.cumsum(rng.normal(0, 0.0005, 400)))
    assert first_alert(Bars(0, 1000, price, rng.exponential(0.01, 400)), RULE) is None
