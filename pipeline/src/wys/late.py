"""How much do a few seconds cost? Measures every announced pump, for buyers of different speed."""

import numpy as np

from wys.bars import make_bars
from wys.trades import Trades

STEP_MS = 250
DELAYS = (0, 2, 5, 10, 20)  # seconds between the announcement and your order
HORIZONS = (60, 120, 300, 900)  # seconds between the announcement and the end
QUIET_SECONDS = 30


def path_after(announced_ms: int, trades: Trades) -> np.ndarray | None:
    """Price every 250 ms from the announcement to fifteen minutes later, or None if unknown."""
    start = announced_ms - QUIET_SECONDS * 1000
    end = announced_ms + (max(HORIZONS) + 1) * 1000
    price = make_bars(trades, start, end, STEP_MS).price
    return None if np.isnan(price[0]) else price[QUIET_SECONDS * 1000 // STEP_MS :]


def late_buyers(paths: np.ndarray) -> list[dict]:
    """One row per delay and horizon. `paths` has one pump per row. Fees are not included."""
    per_second = 1000 // STEP_MS
    rows = []
    for delay in DELAYS:
        paid = paths[:, delay * per_second]
        for horizon in HORIZONS:
            result = paths[:, horizon * per_second] / paid
            rows.append(
                {
                    "delay": delay,
                    "horizon": horizon,
                    "median": float(np.median(result)),
                    "losing": float(np.mean(result < 1)),
                }
            )
    return rows
