"""Turns coin-days into labelled rows: one per opening and per second that follows it."""

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

import numpy as np

from wys.bars import Bars
from wys.corpus import CoinDay
from wys.detector import DEFAULT, features
from wys.signals import (
    DAY,
    SECOND,
    WATCH,
    Flow,
    describe,
    make_flow,
    minutes_from_half_hour,
    openings,
)
from wys.trades import MissingDay, Trades

BEFORE, AFTER = 120, 300  # a pump may start up to two minutes early or five minutes late
MOMENTS = (0, 2, 5, 10, 15, 20, 30, 45, 59)  # seconds after the opening when it is judged


@dataclass(slots=True)
class Studied:
    """What was found on one coin-day."""

    day: CoinDay
    gain: float | None = None  # how far the price got after the announcement, for reporting only
    rows: list[dict] = field(default_factory=list)


def study(coin_day: CoinDay, load: Callable[[str, str], Trades]) -> Studied | None:
    """None when Binance has no trades for that day or for the day before it."""
    try:
        flow, start_ms = whole_flow(coin_day, load)
    except MissingDay:
        return None
    if np.isnan(flow.price[DAY - 3600]):
        return None

    found = openings(flow)
    result = Studied(coin_day)
    if coin_day.pump_ms is not None:
        announced = (coin_day.pump_ms - start_ms) // SECOND
        result.gain = gain_after(flow.high, flow.price, announced)
        near = (found >= announced - BEFORE) & (found <= announced + AFTER)
        found = found[near][:1]  # later openings belong to the same pump
    for opening in found[found < 2 * DAY - WATCH]:
        opened_ms = start_ms + int(opening) * SECOND
        rule = rule_scores(flow, int(opening))
        for elapsed in MOMENTS:
            row = describe(flow, int(opening), int(opening) + elapsed)
            row["from_half_hour"] = minutes_from_half_hour(opened_ms)
            result.rows.append(
                {
                    "id": f"{coin_day.id}-{opening}",
                    "symbol": coin_day.symbol,
                    "day": coin_day.day,
                    "source": coin_day.source,
                    "opened_ms": opened_ms,
                    "pump": coin_day.pump_ms is not None,
                    "rule": float(rule[elapsed]),
                    **row,
                }
            )
    return result


def whole_flow(coin_day: CoinDay, load: Callable[[str, str], Trades]) -> tuple[Flow, int]:
    """The day and the one before it, second by second, and the time of the first second."""
    start_ms = midnight_ms(coin_day) - DAY * SECOND
    pieces = [
        load(f"{coin_day.symbol}BTC", (coin_day.day + timedelta(days=k)).isoformat())
        for k in (-1, 0)
    ]
    return make_flow(join(pieces), start_ms, 2 * DAY), start_ms


def rule_scores(flow: Flow, opening: int) -> np.ndarray:
    """How close the fixed rule is to its alarm at each second. It alerts at 1 or more."""
    history = DEFAULT.memory + DEFAULT.gap + DEFAULT.reach
    window = slice(opening - history, opening + WATCH)
    f = features(Bars(0, SECOND, flow.price[window], flow.value[window]))
    parts = (
        f.rise / DEFAULT.min_rise,
        f.rise_z / DEFAULT.rise_score,
        f.volume_z / DEFAULT.volume_score,
    )
    return np.min(parts, axis=0)[history:]


def gain_after(high: np.ndarray, price: np.ndarray, announced: int) -> float:
    """Best price in the ten minutes after, against the price five minutes before."""
    return float(high[announced - BEFORE : announced + 600].max() / price[announced - 300] - 1)


def join(pieces: list[Trades]) -> Trades:
    return Trades(
        *(np.concatenate([getattr(p, n) for p in pieces]) for n in ("ms", "price", "amount")),
        np.concatenate([p.bought for p in pieces]),
    )


def midnight_ms(coin_day: CoinDay) -> int:
    day = coin_day.day
    return int(datetime(day.year, day.month, day.day, tzinfo=UTC).timestamp() * 1000)
