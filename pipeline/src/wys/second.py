"""The questions of docs/EVALUATION-ADDENDUM.md. Nothing here changes the detector."""

from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import numpy as np
import polars as pl
from sklearn.ensemble import RandomForestClassifier

from wys.bars import make_bars
from wys.corpus import CoinDay
from wys.dataset import study, whole_flow
from wys.events import Event
from wys.late import late_buyers, onset
from wys.learn import WORKERS, matrix, pumps, signal_names, so_far
from wys.measure import first_alarms, in_use, in_use_interval, threshold_for
from wys.signals import SECOND, Flow
from wys.study import BUDGETS, MAIN_MOMENT, READERS, Development, scored_days, summary
from wys.trades import MissingDay, load_trades

ONE_NUMBER = "One number: value traded in 15 s"
PUBLISHED = "Published kind of signals"
SLICE, SLICES, RECENT = 25, 1008, 12  # seconds; seven hours; five minutes


# --- 1. is a model needed at all? ------------------------------------------------------------


def one_number(rows: pl.DataFrame) -> np.ndarray:
    """How many times the usual amount was traded in the last 15 seconds."""
    return rows[f"value_{MAIN_MOMENT}s"].to_numpy()


def one_number_in_use(dev: Development, rows: pl.DataFrame, studied: pl.DataFrame) -> dict:
    """Its thresholds are chosen like the ones of the model: same dates, same budgets."""
    old, new = one_number(dev.rows), one_number(rows)
    unseen = np.isnan(next(iter(dev.scores.values())))
    old = np.where(unseen, np.nan, old)
    out = {}
    for name, budget in BUDGETS.items():
        threshold = threshold_for(dev.rows, scored_days(dev.studied), old, budget)
        out[name] = measured(rows, studied, new, threshold)
    return out


def measured(rows: pl.DataFrame, studied: pl.DataFrame, scores: np.ndarray, at: float) -> dict:
    return {
        **in_use(rows, studied, scores, at),
        "interval": in_use_interval(rows, studied, scores, at),
    }


# --- 2. the published signals on these cases -------------------------------------------------


def published_signals(flow: Flow, opening: int) -> dict[str, float]:
    """Slices of 25 seconds against the last seven hours, ending 15 seconds after the opening."""
    now = opening + MAIN_MOMENT + 1
    window = slice(now - SLICE * SLICES, now)
    out = {}
    for name in ("rush", "trades", "value"):
        slices = getattr(flow, name)[window].reshape(SLICES, SLICE).sum(1)
        out[f"std_{name}"] = slices[-RECENT:].std() / max(slices.std(), 1e-9)
        out[f"avg_{name}"] = slices[-1] / max(slices.mean(), 1e-9)
        out[f"z_{name}"] = (slices[-1] - slices.mean()) / max(slices.std(), 1e-9)
    price = flow.price[window].reshape(SLICES, SLICE)[:, -1]
    moves = np.nan_to_num(np.diff(np.log(price)))
    out["std_price"] = moves[-RECENT:].std() / max(moves.std(), 1e-9)
    out["avg_price"] = moves[-1]
    out["z_price"] = (moves[-1] - moves.mean()) / max(moves.std(), 1e-9)
    return out


class _Describe:
    """Picklable, so that the worker processes can use it."""

    def __init__(self, data: Path) -> None:
        self.raw = data / "raw"

    def __call__(self, task: tuple[CoinDay, list[tuple[str, int]]]) -> list[dict]:
        day, cases = task
        flow, start = whole_flow(day, lambda p, d: load_trades(p, d, self.raw))
        return [
            {"id": name, **published_signals(flow, int((ms - start) // SECOND))}
            for name, ms in cases
        ]


def published_score(dev: Development, rows: pl.DataFrame, data: Path) -> dict:
    here = pl.concat([dev.rows, rows]).filter(pl.col("elapsed") == MAIN_MOMENT)
    cases: dict[tuple, list] = {}
    for r in here.select("symbol", "day", "id", "opened_ms").iter_rows():
        cases.setdefault(r[:2], []).append(r[2:])
    tasks = [(CoinDay(s, d, None, ""), found) for (s, d), found in cases.items()]
    with ProcessPoolExecutor(READERS) as pool:
        told = pl.DataFrame(
            [r for part in pool.map(_Describe(data), tasks, chunksize=8) for r in part]
        )
    names = [c for c in told.columns if c != "id"]
    old = dev.rows.filter(pl.col("elapsed") == MAIN_MOMENT).join(told, on="id")
    new = rows.filter(pl.col("elapsed") == MAIN_MOMENT).join(told, on="id")
    model = RandomForestClassifier(
        200, max_depth=5, random_state=1, n_jobs=WORKERS, class_weight="balanced"
    ).fit(old.select(names).to_numpy(), pumps(old))
    return summary(new, model.predict_proba(new.select(names).to_numpy())[:, 1])


# --- 3. announcements that failed ------------------------------------------------------------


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


# --- 5. is the alarm good advice for selling? ------------------------------------------------

BUY_AFTER = 5
WAITS = {"30 seconds": 30, "1 minute": 60, "2 minutes": 120, "15 minutes": 900}
DROP = 0.10
LAST = 900  # seconds after the purchase


def exits(
    rows: pl.DataFrame, scores: np.ndarray, thresholds: dict[str, float], data: Path
) -> list[dict]:
    """Every pump that opened a case, bought 5 s after the opening, sold in different ways."""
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
    return [_outcome(way, found) for way, found in ways.items()]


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


# --- 6. how much do the seconds cost? --------------------------------------------------------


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
