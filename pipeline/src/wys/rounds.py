"""Builds the rounds people play. Pure functions: trades in, plain values out."""

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Literal

import numpy as np

from wys.bars import make_bars
from wys.detector import DEFAULT, Rule
from wys.trades import Trades

SECOND = 1000
STEP_MS = 250
STEPS = 480  # two minutes
DELAY_STEPS = 4  # one second between deciding and selling
BUY_DELAY = 5  # seconds to read the message, type the coin and buy: a quick member
WATCH = 60
Kind = Literal["pump", "ordinary"]


class NotPlayable(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class Round:
    kind: Kind
    coin: str
    moment_ms: int
    skipped: bool  # the detector raised the alarm before you bought, so it stayed out
    alert_index: int | None
    price: np.ndarray

    @property
    def until_ms(self) -> int:
        return self.bought_ms + STEPS * STEP_MS

    @property
    def bought_ms(self) -> int:
        return self.moment_ms + BUY_DELAY * SECOND

    @property
    def id(self) -> str:
        stamp = datetime.fromtimestamp(self.moment_ms / 1000, UTC).strftime("%Y%m%d-%H%M%S")
        return f"{self.coin}-{stamp}"

    @property
    def detector_result(self) -> float:
        """What the detector has at the end for each $1."""
        if self.skipped:
            return 1.0
        if self.alert_index is None:
            return float(self.price[-1])
        return float(self.price[self.alert_index + DELAY_STEPS])

    def as_json(self) -> dict:
        if self.skipped:
            detector = {"action": "skipped"}
        elif self.alert_index is None:
            detector = {"action": "held"}
        else:
            detector = {"action": "sold", "index": self.alert_index}
        return {
            "id": self.id,
            "kind": self.kind,
            "coin": self.coin,
            "boughtAt": self.bought_ms,
            "announcedAt": self.moment_ms if self.kind == "pump" else None,
            "detector": detector,
            "price": [float(f"{p:.5g}") for p in self.price],
        }


def build_round(
    kind: Kind, coin: str, moment_ms: int, trades: Trades, alarm_ms: int | None
) -> Round:
    """`moment_ms` is the announcement of a pump, or the start of an ordinary rise.

    `alarm_ms` is when the detector knew, or None if it never raised the alarm.
    """
    bought = moment_ms + BUY_DELAY * SECOND
    price = make_bars(trades, bought, bought + STEPS * STEP_MS, STEP_MS).price
    if np.isnan(price[0]):
        raise NotPlayable(f"{coin}: nobody had traded yet when you bought")

    after_buying = None if alarm_ms is None else alarm_ms - bought
    skipped = after_buying is not None and after_buying <= 0
    index = None if after_buying is None or skipped else after_buying // STEP_MS
    if index is not None and index + DELAY_STEPS >= STEPS:
        index = None
    return Round(kind, coin, moment_ms, skipped, index, price / price[0])


def steepest_minute(trades: Trades, rule: Rule = DEFAULT) -> int:
    """Start of the strongest one-minute rise of the day, for ordinary rounds.

    It looks at the whole day on purpose: it chooses what to play, it does not predict.
    """
    start = int(trades.ms[0] // SECOND * SECOND)
    bars = make_bars(trades, start, int(trades.ms[-1]), SECOND)
    log_price = np.log(bars.price)
    first = rule.memory + rule.gap + rule.reach + WATCH
    last = log_price.size - BUY_DELAY - STEPS * STEP_MS // SECOND
    if last <= first:
        raise NotPlayable("Too few hours of trading that day")
    rise = log_price[first + 60 : last + 60] - log_price[first:last]
    return start + (first + int(np.argmax(rise))) * SECOND


def looks_scheduled(moment_ms: int, margin_minutes: int = 5) -> bool:
    """Pump groups announce at round times. A rise that starts near one may be unlisted."""
    minute = moment_ms / 60_000 % 30
    return min(minute, 30 - minute) < margin_minutes
