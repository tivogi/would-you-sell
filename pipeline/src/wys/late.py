"""How much do a few seconds cost? Measures every announced pump, for buyers of different speed."""

import numpy as np

from wys.bars import make_bars
from wys.trades import Trades

STEP_MS = 250
DELAYS = (0, 1, 2, 5, 10, 20)  # seconds between the start of the clock and your order
HORIZONS = (60, 120, 300, 900)  # seconds between the announcement and the end
QUIET_SECONDS = 30


def path_after(announced_ms: int, trades: Trades) -> np.ndarray | None:
    """Price every 250 ms from the announcement to fifteen minutes later, or None if unknown."""
    start = announced_ms - QUIET_SECONDS * 1000
    end = announced_ms + (max(HORIZONS) + 1) * 1000
    price = make_bars(trades, start, end, STEP_MS).price
    return None if np.isnan(price[0]) else price[QUIET_SECONDS * 1000 // STEP_MS :]


def onset(announced_ms: int, trades: Trades) -> tuple[int, np.ndarray] | None:
    """The second in which the price first moved 3%, from the announced minute, and what came next.

    The list says minutes. Some coins had already moved when the minute began. A second is only
    known once it is over, so what comes next starts when the crossing second ends.
    """
    start = announced_ms - 600_000
    around = make_bars(trades, start, announced_ms + 300_000, 1000).price
    if np.isnan(around[0]):
        return None
    moved = np.flatnonzero(around[480:] >= 1.03 * np.median(around[:480]))
    if not moved.size:
        return None
    second = int(moved[0]) - 120
    path = path_after(announced_ms + (second + 1) * 1000, trades)
    return None if path is None else (second, path)


def late_buyers(paths: np.ndarray) -> list[dict]:
    """One row per delay and horizon. `paths` has one pump per row. Fees are not included."""
    per_second = 1000 // STEP_MS
    picks = np.random.default_rng(0).integers(len(paths), size=(2000, len(paths)))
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
                    "median_95": _middle(np.median(result[picks], axis=1)),
                    "losing": float(np.mean(result < 1)),
                    "losing_95": _middle(np.mean(result[picks] < 1, axis=1)),
                }
            )
    return rows


def _middle(values: np.ndarray) -> tuple[float, float]:
    low, high = np.percentile(values, [2.5, 97.5])
    return float(low), float(high)
