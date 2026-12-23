"""Baseline pump detector. Causal by construction, and tests/test_no_lookahead.py proves it.

It never receives the coin name, so it cannot behave differently for a known case.
"""

from dataclasses import dataclass

import numpy as np

from wys.bars import Bars


@dataclass(frozen=True, slots=True)
class Rule:
    memory: int = 1800  # one-second steps of history that define "normal"
    gap: int = 5  # steps left out, so a move cannot hide inside its own baseline
    reach: int = 5  # steps over which the rise is measured
    min_rise: float = 0.03
    rise_score: float = 8.0
    volume_score: float = 8.0


DEFAULT = Rule()


@dataclass(frozen=True, slots=True)
class Features:
    rise: np.ndarray
    rise_z: np.ndarray
    volume_z: np.ndarray


def features(bars: Bars, rule: Rule = DEFAULT) -> Features:
    log_price = np.log(bars.price)
    size = log_price.size
    rise = np.zeros(size)
    rise[rule.reach :] = log_price[rule.reach :] - log_price[: -rule.reach]
    volume = np.convolve(bars.volume, np.ones(rule.reach))[:size]
    return Features(rise, _robust_z(rise, rule), _robust_z(np.log1p(volume * 1e4), rule))


def alerts(bars: Bars, rule: Rule = DEFAULT) -> np.ndarray:
    """True on every step that looks like a pump, judged only by what came before it."""
    f = features(bars, rule)
    return (
        (f.rise >= rule.min_rise)
        & (f.rise_z >= rule.rise_score)
        & (f.volume_z >= rule.volume_score)
    )


def first_alert(bars: Bars, rule: Rule = DEFAULT, since: int = 0) -> int | None:
    """Index of the first alert at or after `since`, or None."""
    where = np.flatnonzero(alerts(bars, rule)[since:])
    return since + int(where[0]) if where.size else None


def _robust_z(values: np.ndarray, rule: Rule) -> np.ndarray:
    out = np.zeros(values.size)
    for i in range(rule.memory + rule.gap, values.size):
        past = values[i - rule.memory - rule.gap : i - rule.gap]
        middle = np.median(past)
        spread = 1.4826 * np.median(np.abs(past - middle))
        out[i] = (values[i] - middle) / max(spread, 1e-3)
    return out
