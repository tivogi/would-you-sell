"""Turns trades into fixed steps. Each step only uses trades that already happened."""

from dataclasses import dataclass

import numpy as np

from wys.trades import Trades


@dataclass(frozen=True, slots=True)
class Bars:
    start_ms: int
    step_ms: int
    price: np.ndarray  # volume-weighted price, carried forward when nobody trades
    volume: np.ndarray  # value traded in the quote currency


def make_bars(trades: Trades, start_ms: int, end_ms: int, step_ms: int) -> Bars:
    count = (end_ms - start_ms) // step_ms
    inside = (trades.ms >= start_ms) & (trades.ms < start_ms + count * step_ms)
    slot = (trades.ms[inside] - start_ms) // step_ms
    value = trades.price[inside] * trades.amount[inside]
    volume = np.bincount(slot, weights=value, minlength=count)
    units = np.bincount(slot, weights=trades.amount[inside], minlength=count)

    before = trades.price[trades.ms < start_ms]
    last = float(before[-1]) if before.size else float("nan")
    price = np.empty(count)
    for i in range(count):
        if units[i] > 0:
            last = volume[i] / units[i]
        price[i] = last
    return Bars(start_ms, step_ms, price, volume)
