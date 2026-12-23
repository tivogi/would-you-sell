"""An invented market for tests: two quiet days, with a pump if asked."""

import numpy as np

from wys.signals import DAY, SECOND
from wys.trades import Trades


def market(seed: int = 1, pump_at: int | None = None, start_ms: int = 0) -> Trades:
    rng = np.random.default_rng(seed)
    ms = np.sort(rng.integers(0, 2 * DAY * SECOND, 12_000))
    price = 1e-5 * np.exp(np.cumsum(rng.normal(0, 0.0003, ms.size)))
    amount = rng.exponential(300, ms.size)
    bought = rng.random(ms.size) < 0.5
    if pump_at is not None:
        burst = pump_at * SECOND + np.repeat(np.sort(rng.integers(0, 40 * SECOND, 300)), 4)
        level = price[np.searchsorted(ms, pump_at * SECOND) - 1]
        climb = level * (1 + 0.5 * (burst - pump_at * SECOND) / (40 * SECOND))
        ms, price, amount, bought = (
            np.concatenate(pair)
            for pair in (
                (ms, burst),
                (price, climb),
                (amount, rng.exponential(5000, burst.size)),
                (bought, np.ones(burst.size, dtype=bool)),
            )
        )
        order = np.argsort(ms, kind="stable")
        ms, price, amount, bought = ms[order], price[order], amount[order], bought[order]
    return Trades(ms + start_ms, price, amount, bought)
