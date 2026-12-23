"""From the two public lists to scores. The newest dates are touched only by `newest`."""

import hashlib
import os
from collections import Counter
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from dataclasses import astuple, dataclass, replace
from datetime import timedelta
from pathlib import Path

import numpy as np
import polars as pl
from sklearn.isotonic import IsotonicRegression
from sklearn.metrics import average_precision_score, roc_auc_score

from wys.corpus import (
    ARDIA_URL,
    EMBARGO_DAYS,
    TEST_FROM,
    CoinDay,
    failed_days,
    ordinary_days,
    parse_announcements,
    pump_days,
)
from wys.dataset import MOMENTS, Studied, study
from wys.events import DATASET_URL, parse_events
from wys.learn import (
    CANDIDATES,
    STEPS,
    calibrator,
    forward_scores,
    matrix,
    pumps,
    signal_names,
    so_far,
)
from wys.measure import interval, ranking, threshold_for
from wys.trades import MissingDay, fetch_trades, load_event_list, load_trades

PER_PUMP = 6
MAIN_MOMENT = 15  # seconds after the opening. The headline number is taken here
BUDGETS = {"careful": 1.0, "quick": 5.0}  # false alarms per 100 coin-days
CHOSEN = "Extra trees"  # ties with the blend of three models and is one model
WITH_CLOCK = "Extra trees and the clock"
RULE = "Fixed rule"
FAMILIES = {  # removed one at a time, to see what each kind of signal is worth
    "price": ("rise", "below_day", "fall_from"),
    "amount traded": ("value", "usual_value", "quiet", "size"),
    "number of trades": ("trades", "active"),
    "who is in a hurry": ("rush", "bought"),
}
READERS = max(1, (os.cpu_count() or 2) // 2)
CALM_MS = 3 * 60 * 60 * 1000
SHUFFLES = 10


def coin_days(config: dict, data: Path) -> list[CoinDay]:
    found, _, known = announced(config, data)
    return found + ordinary_days(found, known, PER_PUMP)


def announced(
    config: dict, data: Path
) -> tuple[list[CoinDay], list[CoinDay], list[tuple[str, int]]]:
    """Pumps that worked, announcements that failed, and every announcement on any exchange."""
    text = load_event_list(
        DATASET_URL.format(ref=config["dataset_commit"]),
        config["dataset_sha256"],
        data / "pump_telegram.csv",
    )
    ardia = config["ardia"]
    more = parse_announcements(
        load_event_list(
            ARDIA_URL.format(ref=ardia["commit"]), ardia["sha256"], data / "list_pd_events.csv"
        )
    )
    known = [(e.symbol, e.announced_ms) for e in parse_events(text, exchange=None)]
    known += [(a.symbol, a.announced_ms) for a in more]
    found = pump_days(parse_events(text), more)
    return found, failed_days(found, more), known


def collect(days: list[CoinDay], data: Path) -> Counter:
    """Downloads each day and the one before it. Safe to interrupt and repeat."""
    files = sorted({(d.symbol, d.day + timedelta(days=k)) for d in days for k in (-1, 0)})

    def get(file: tuple) -> str:
        try:
            fetch_trades(f"{file[0]}BTC", file[1].isoformat(), data / "raw")
        except MissingDay:
            return "not published"
        return "ready"

    with ThreadPoolExecutor(12) as pool:
        return Counter(pool.map(get, files))


class _Load:
    """Picklable, so that the worker processes can use it."""

    def __init__(self, data: Path) -> None:
        self.raw = data / "raw"

    def __call__(self, coin_day: CoinDay) -> Studied | None:
        return study(coin_day, lambda pair, day: load_trades(pair, day, self.raw))


def tables(days: list[CoinDay], data: Path) -> tuple[pl.DataFrame, pl.DataFrame]:
    """Openings and studied days, computed once per version of the code that defines them."""
    code = Path(__file__).parent
    recipe = "".join((code / f"{m}.py").read_text("utf-8") for m in ("signals", "dataset"))
    key = hashlib.sha256((recipe + repr([astuple(d) for d in days])).encode()).hexdigest()[:12]
    paths = data / f"openings-{key}.parquet", data / f"studied-{key}.parquet"
    if not all(p.exists() for p in paths):
        with ProcessPoolExecutor(READERS) as pool:
            found = [s for s in pool.map(_Load(data), days, chunksize=8) if s]
        rows = pl.DataFrame([r for s in found for r in s.rows], infer_schema_length=None)
        studied = pl.DataFrame(
            [
                {
                    "symbol": s.day.symbol,
                    "day": s.day.day,
                    "source": s.day.source,
                    "gain": s.gain,
                    "opened": bool(s.rows),
                }
                for s in found
            ],
            infer_schema_length=None,
        )
        rows.sort("day", "opened_ms", "symbol", "elapsed").write_parquet(paths[0])
        studied.sort("day", "symbol").write_parquet(paths[1])
    return pl.read_parquet(paths[0]), pl.read_parquet(paths[1])


def split(table: pl.DataFrame) -> tuple[pl.DataFrame, pl.DataFrame]:
    """Development and test, without the week on each side of the border."""
    border = pl.lit(TEST_FROM)
    gap = timedelta(days=EMBARGO_DAYS)
    day = pl.col("day")
    return table.filter(day < border - gap), table.filter(day >= border + gap)


def by_moment(rows: pl.DataFrame, scores: np.ndarray) -> list[dict]:
    truth, elapsed = pumps(rows), rows["elapsed"].to_numpy()
    out = []
    for moment in MOMENTS:
        here = (elapsed == moment) & ~np.isnan(scores)
        out.append({"moment": moment, **ranking(truth[here], scores[here])})
    return out


def scored_days(studied: pl.DataFrame) -> pl.DataFrame:
    return studied.filter(pl.col("day") >= STEPS[0])


def at_main(rows: pl.DataFrame, scores: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    here = (rows["elapsed"].to_numpy() == MAIN_MOMENT) & ~np.isnan(scores)
    return pumps(rows)[here], scores[here], rows["day"].to_numpy()[here]


def summary(rows: pl.DataFrame, scores: np.ndarray) -> dict:
    truth, values, days = at_main(rows, scores)
    return {
        **ranking(truth, values),
        "roc_auc_95": interval(roc_auc_score, truth, values, days),
        "pr_auc_95": interval(average_precision_score, truth, values, days),
        "pumps": int(truth.sum()),
        "ordinary": int((1 - truth).sum()),
    }


@dataclass(slots=True)
class Development:
    """Everything decided before the newest dates are opened."""

    rows: pl.DataFrame
    studied: pl.DataFrame
    scores: dict[str, np.ndarray]
    thresholds: dict[str, float]
    calibrate: IsotonicRegression


def develop(rows: pl.DataFrame, studied: pl.DataFrame) -> Development:
    names = signal_names(rows)
    with_clock = signal_names(rows, clock=True)
    scores = {label: forward_scores(rows, names, make) for label, make in CANDIDATES.items()}
    scores[WITH_CLOCK] = forward_scores(rows, with_clock, CANDIDATES[CHOSEN])
    for family, prefixes in FAMILIES.items():
        kept = [n for n in names if not n.startswith(prefixes)]
        scores[f"without {family}"] = forward_scores(rows, kept, CANDIDATES[CHOSEN])
    unseen = np.isnan(scores[CHOSEN])
    scores[RULE] = np.where(unseen, np.nan, rows["rule"].to_numpy())
    scores = {label: so_far(rows, s) for label, s in scores.items()}
    days = scored_days(studied)
    truth, values, _ = at_main(rows, scores[CHOSEN])
    return Development(
        rows,
        studied,
        scores,
        {b: threshold_for(rows, days, scores[CHOSEN], limit) for b, limit in BUDGETS.items()},
        calibrator(values, truth),
    )


def frozen(dev: Development) -> Callable[[np.ndarray], np.ndarray]:
    """The published detector: trained once, with development dates only."""
    names = signal_names(dev.rows)
    model = CANDIDATES[CHOSEN]().fit(matrix(dev.rows, names), pumps(dev.rows))
    return lambda x: model.predict_proba(x)[:, 1]


def newest(dev: Development, rows: pl.DataFrame) -> dict[str, np.ndarray]:
    """Trains once on all of development and scores the dates nobody has looked at."""
    scores = {RULE: rows["rule"].to_numpy()}
    for label, clock in ((CHOSEN, False), (WITH_CLOCK, True)):
        names = signal_names(rows, clock)
        model = CANDIDATES[CHOSEN]().fit(matrix(dev.rows, names), pumps(dev.rows))
        scores[label] = model.predict_proba(matrix(rows, names))[:, 1]
    return {label: so_far(rows, s) for label, s in scores.items()}


def placebo(dev: Development, rows: pl.DataFrame, days: list[CoinDay], data: Path) -> dict:
    """Two ways to catch a shortcut: the calm hours of pump days, and labels in random order."""
    names = signal_names(rows)
    x, y = matrix(dev.rows, names), pumps(dev.rows)
    model = CANDIDATES[CHOSEN]().fit(x, y)
    first, last = rows["day"].min(), rows["day"].max()
    hidden = [replace(d, pump_ms=None) for d in days if d.pump_ms and first <= d.day <= last]
    announced = {d.id: d.pump_ms for d in days if d.pump_ms}
    with ProcessPoolExecutor(READERS) as pool:
        found = [s for s in pool.map(_Load(data), hidden, chunksize=4) if s]
    calm = pl.DataFrame(
        [r for s in found for r in s.rows if r["opened_ms"] < announced[s.day.id] - CALM_MS],
        infer_schema_length=None,
    )
    calm_scores = so_far(calm, model.predict_proba(matrix(calm, names))[:, 1])
    ended = calm["elapsed"].to_numpy() == MOMENTS[-1]

    _, first_row, case = np.unique(dev.rows["id"], return_index=True, return_inverse=True)
    here = rows.filter(pl.col("elapsed") == MAIN_MOMENT)
    unseen, truth, guessed = matrix(here, names), pumps(here), []
    for seed in range(SHUFFLES):
        mixed = np.random.default_rng(seed).permutation(y[first_row])[case]
        guesses = CANDIDATES[CHOSEN]().fit(x, mixed).predict_proba(unseen)[:, 1]
        guessed.append(float(roc_auc_score(truth, guesses)))
    return {
        "rises": int(ended.sum()),
        "alarmed": int((calm_scores[ended] >= dev.thresholds["quick"]).sum()),
        "shuffled_roc_auc": [min(guessed), float(np.mean(guessed)), max(guessed)],
    }
