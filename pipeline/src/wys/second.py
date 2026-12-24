"""Questions asked after the first report, in docs/EVALUATION-ADDENDUM.md and its sequel.

Nothing here changes the detector.
"""

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import polars as pl

from wys.bars import make_bars
from wys.corpus import CoinDay
from wys.dataset import study
from wys.events import Event
from wys.late import late_buyers, onset
from wys.learn import matrix, signal_names, so_far
from wys.measure import first_alarms
from wys.signals import SECOND
from wys.study import READERS
from wys.trades import MissingDay, load_trades

# --- announcements that failed ------------------------------------------------------------


def failed(
    days: list[CoinDay],
    predict: Callable[[np.ndarray], np.ndarray],
    thresholds: dict[str, float],
    data: Path,
) -> dict:
    def look(day: CoinDay):
        return study(day, lambda p, d: load_trades(p, d, data / "raw"))

    with ThreadPoolExecutor(READERS) as pool:
        found = [s for s in pool.map(look, days) if s]
    rows = pl.DataFrame([r for s in found for r in s.rows], infer_schema_length=None)
    scores = so_far(rows, predict(matrix(rows, signal_names(rows))))
    gains = np.array([s.gain for s in found])
    return {
        "announced": len(days),
        "studied": len(found),
        "rose_5": int((gains >= 0.05).sum()),
        "opened": rows["id"].n_unique(),
        "alarmed": {k: first_alarms(rows, scores, t).height for k, t in thresholds.items()},
    }


# --- is the alarm good advice for selling? ------------------------------------------------

BUY_AFTER = 5
WAITS = {"30 seconds": 30, "1 minute": 60, "2 minutes": 120, "15 minutes": 900}
DROP = 0.10
LAST = 900  # seconds after the purchase


def exits(
    rows: pl.DataFrame, scores: np.ndarray, thresholds: dict[str, float], data: Path
) -> dict[str, list[dict]]:
    """Every pump that opened a case, bought 5 s after the opening, sold in different ways.

    "everybody" has all of them. The rest compares each threshold with the fixed waits in the pumps
    in which its owner did buy, because whoever stays out cannot lose.
    """
    alarms = {
        name: {
            a["id"]: int(a["elapsed"])
            for a in first_alarms(rows, scores, t).filter("pump").iter_rows(named=True)
        }
        for name, t in thresholds.items()
    }
    cases = rows.filter(pl.col("pump")).unique("id").sort("opened_ms")

    def path(case: dict) -> np.ndarray:
        day = case["day"].isoformat()
        trades = load_trades(f"{case['symbol']}BTC", day, data / "raw")
        start = case["opened_ms"]
        return make_bars(trades, start, start + 1_000 * SECOND, SECOND).price

    ways: dict[str, list] = {}
    with ThreadPoolExecutor(READERS) as pool:
        paths = list(pool.map(path, cases.iter_rows(named=True)))
    for case, price in zip(cases["id"], paths, strict=True):
        for way, result in sold(price, {n: alarms[n].get(case) for n in thresholds}).items():
            ways.setdefault(way, []).append(result)
    waits = [way for way in ways if not way.startswith("detector")]
    out = {"everybody": [_outcome(way, found) for way, found in ways.items()]}
    for name in thresholds:
        mine = ways[f"detector, {name}"]
        out[name] = [
            _outcome(way, [r for r, (_, away) in zip(ways[way], mine, strict=True) if not away])
            for way in (f"detector, {name}", *waits)
        ]
    return out


def sold(price: np.ndarray, rang: dict[str, int | None]) -> dict[str, tuple[float, bool]]:
    """What $1 became, and whether it was never spent, for each way of selling.

    `price` has one value per second from the opening. An alarm at second s is known when that
    second ends, and every order takes one more.
    """
    path = price[BUY_AFTER:] / price[BUY_AFTER]
    out = {}
    for name, second in rang.items():
        if second is not None and second + 1 <= BUY_AFTER:
            out[f"detector, {name}"] = (1.0, True)
        else:
            after = LAST if second is None else second + 2 - BUY_AFTER
            out[f"detector, {name}"] = (float(path[after]), False)
    top = np.maximum.accumulate(path[: LAST + 1])
    fell = np.flatnonzero(path[: LAST + 1] <= top * (1 - DROP))
    out["a fall of 10%"] = (float(path[int(fell[0]) + 2 if fell.size else LAST]), False)
    return out | {name: (float(path[s]), False) for name, s in WAITS.items()}


def _outcome(name: str, found: list[tuple[float, bool]]) -> dict:
    result = np.array([r for r, _ in found])
    out = np.array([o for _, o in found])
    return {
        "way": name,
        "pumps": result.size,
        "never_bought": int(out.sum()),
        "median": float(np.median(result)),
        "mean": float(result.mean()),
        "losing": float(np.mean(result < 1)),
        "worst_tenth": float(np.quantile(result, 0.1)),
    }


# --- how much do the seconds cost? --------------------------------------------------------


def seconds_that_cost(events: list[Event], data: Path) -> dict:
    def look(event: Event):
        try:
            return onset(
                event.announced_ms, load_trades(f"{event.symbol}BTC", event.day, data / "raw")
            )
        except MissingDay:
            return None

    with ThreadPoolExecutor(READERS) as pool:
        found = [f for f in pool.map(look, events) if f]
    late = np.array([s for s, _ in found])
    paths = np.array([p for _, p in found])
    return {
        "pumps": len(found),
        "moved_before_the_minute": float(np.mean(late < 0)),
        "onset_seconds": [float(v) for v in np.percentile(late, [5, 50, 95])],
        "rows": [r for r in late_buyers(paths) if r["horizon"] == 900],
    }
