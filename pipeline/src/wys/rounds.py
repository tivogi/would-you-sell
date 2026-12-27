"""Builds the rounds people play. Pure functions: trades in, plain values out."""

from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime

import numpy as np

from wys.bars import make_bars
from wys.trades import Trades

SECOND = 1000
STEP_MS = 250
STEPS = 480  # two minutes
DELAY_STEPS = 4  # one second between deciding and selling
BUY_DELAY = 5  # seconds between the start of the rise and your purchase: a quick person
BEFORE = 10  # seconds before the start of the rise, to show where the price came from
LATER = 900  # seconds after the purchase. Whoever has not sold gets the price of that moment
REST_STEP = 10  # seconds between two prices of the rest: the thirteen minutes after the two played
HOUR = 3600


class NotPlayable(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class Before:
    """The hour before the rise. Whoever knew the coin beforehand was buying then."""

    times_usual: float  # value bought, against the median hour of the day before
    price: float  # what they paid on average, against what you paid


@dataclass(frozen=True, slots=True)
class Round:
    coin: str
    opened_ms: int
    announced_ms: int | None  # None for an ordinary rise
    alert_index: int | None  # step of the alarm, counted from your purchase. None if it never rang
    climb: np.ndarray  # ten calm seconds, and the five between the start and your purchase
    price: np.ndarray
    rest: np.ndarray  # from the end of the two minutes to fifteen minutes after buying
    before: Before | None
    watched: list[tuple[int, list[float]]]  # step in which each stretch begins, one score a second
    times_usual: (
        float | None
    )  # value traded in the five seconds before the alarm, against the usual

    @property
    def bought_ms(self) -> int:
        return self.opened_ms + BUY_DELAY * SECOND

    @property
    def id(self) -> str:
        stamp = datetime.fromtimestamp(self.opened_ms / 1000, UTC).strftime("%Y%m%d-%H%M%S")
        return f"{self.coin}-{stamp}"

    @property
    def skipped(self) -> bool:
        """The alarm came before you bought, so the detector stayed out."""
        return self.alert_index is not None and self.alert_index <= 0

    @property
    def later(self) -> float:
        """What whoever never sold has for each $1."""
        return float(self.rest[-1])

    @property
    def detector_result(self) -> float:
        """What the detector has at the end for each $1."""
        if self.skipped:
            return 1.0
        if self.alert_index is None:
            return self.later
        return float(self.price[self.alert_index + DELAY_STEPS])

    def as_json(self) -> dict:
        if self.alert_index is None:
            detector = {"action": "held"}
        else:
            action = "skipped" if self.skipped else "sold"
            index, times = self.alert_index, self.times_usual
            detector = {"action": action, "index": index, "timesUsual": times}
        detector["watched"] = [{"at": at, "scores": scores} for at, scores in self.watched]
        before = self.before and {
            "timesUsual": round(self.before.times_usual, 1),
            "price": round(self.before.price, 3),
        }
        return {
            "id": self.id,
            "kind": "ordinary" if self.announced_ms is None else "pump",
            "coin": self.coin,
            "boughtAt": self.bought_ms,
            "announcedAt": self.announced_ms,
            "detector": detector,
            "before": before,
            **{
                k: [float(f"{p:.5g}") for p in getattr(self, k)] for k in ("climb", "price", "rest")
            },
        }


def build_round(
    coin: str,
    opened_ms: int,
    trades: Trades,
    *,
    announced_ms: int | None = None,
    alarm_ms: int | None = None,
    watched: Sequence[tuple[int, list[float]]] = (),
    times_usual: float | None = None,
) -> Round:
    """`opened_ms` is when the rise began. `alarm_ms`, when the detector knew, or None if never.

    `watched` says how suspicious the detector was, one score a second from each moment on.
    """
    bought = opened_ms + BUY_DELAY * SECOND
    shown = opened_ms - BEFORE * SECOND
    around = make_bars(trades, shown, bought + (LATER + 1) * SECOND, STEP_MS).price
    if np.isnan(around[0]):
        raise NotPlayable(f"{coin}: nobody had traded yet when it began to rise")
    waited = (bought - shown) // STEP_MS
    around = around / around[waited]
    paid = float(make_bars(trades, bought, bought + STEP_MS, STEP_MS).price[0])
    price = around[waited:]
    every = REST_STEP * SECOND // STEP_MS

    index = None if alarm_ms is None else (alarm_ms - bought) // STEP_MS
    if index is not None and index + DELAY_STEPS >= STEPS:
        index = None
    return Round(
        coin,
        opened_ms,
        announced_ms,
        index,
        around[:waited],
        price[:STEPS],
        price[STEPS + every : LATER * SECOND // STEP_MS + 1 : every],
        None if announced_ms is None else hour_before(trades, opened_ms, paid),
        list(_on_screen(watched, bought, shown)),
        None if index is None else times_usual,
    )


def _on_screen(
    watched: Sequence[tuple[int, list[float]]], bought: int, shown: int
) -> Iterator[tuple[int, list[float]]]:
    """The seconds that the round shows. A second is painted once it is over."""
    for start, scores in watched:
        first = max(0, (shown - start) // SECOND + 1)
        last = (bought + STEPS * STEP_MS - start - 1) // SECOND + 1
        if scores[first:last]:
            yield (start + first * SECOND - bought) // STEP_MS, scores[first:last]


def hour_before(trades: Trades, opened_ms: int, paid: float) -> Before | None:
    """Who was already in? None when nobody bought, or when there is no usual hour to compare."""
    hours = (opened_ms - trades.ms) // (HOUR * SECOND)
    bought = trades.bought & (trades.ms < opened_ms) & (hours < 24)
    value = np.bincount(hours[bought], weights=(trades.price * trades.amount)[bought], minlength=24)
    usual = float(np.median(value[1:]))
    last = bought & (hours == 0)
    if usual == 0 or not last.any():
        return None
    average = value[0] / float(trades.amount[last].sum())
    return Before(float(value[0]) / usual, average / paid)


def looks_scheduled(moment_ms: int, margin_minutes: int = 5) -> bool:
    """Pump groups announce at round times. A rise that starts near one may be unlisted."""
    minute = moment_ms / 60_000 % 30
    return min(minute, 30 - minute) < margin_minutes
