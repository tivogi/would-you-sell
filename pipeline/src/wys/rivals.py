"""What the model has to beat: every signal alone, and the published kind of signals.

They get the same treatment as the model. Whatever is chosen or trained uses development dates
only, and each one gets two thresholds for the same two budgets of false alarms.
"""

import hashlib
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import polars as pl
from sklearn.ensemble import RandomForestClassifier

from wys.corpus import CoinDay
from wys.dataset import whole_flow
from wys.learn import WORKERS, forward_scores, matrix, pumps, signal_names, so_far
from wys.measure import in_use, in_use_interval, threshold_for
from wys.signals import SECOND, Flow
from wys.study import (
    BUDGETS,
    CHOSEN,
    READERS,
    RULE,
    WITH_CLOCK,
    Development,
    scored_days,
    summary,
)
from wys.trades import load_trades

SLICE, SLICES, RECENT = 25, 1008, 12  # seconds; seven hours; five minutes
CLOCK = ("hour_sin", "hour_cos", "minute_sin", "minute_cos")
MINUTE, HOUR, DAY = 60, 3600, 86_400


def measured(rows: pl.DataFrame, studied: pl.DataFrame, scores: np.ndarray, at: float) -> dict:
    return {
        **in_use(rows, studied, scores, at),
        "interval": in_use_interval(rows, studied, scores, at),
    }


def _as_the_model(
    dev: Development, rows: pl.DataFrame, studied: pl.DataFrame, old: np.ndarray, new: np.ndarray
) -> dict:
    """Thresholds from development, results from the newest dates."""
    days, out = scored_days(dev.studied), {}
    for budget, limit in BUDGETS.items():
        at = threshold_for(dev.rows, days, old, limit)
        out[budget] = {
            "development": in_use(dev.rows, days, old, at),
            **measured(rows, studied, new, at),
        }
    return out


# --- one signal alone ------------------------------------------------------------------------


def alone(rows: pl.DataFrame, signal: str, sign: int) -> np.ndarray:
    return sign * matrix(rows, [signal])[:, 0]


def best_alone(dev: Development) -> dict[str, tuple[str, int, float]]:
    """For each budget, the signal that alone catches most pumps on development dates.

    Every signal of the model is tried, in both directions. One winner per budget, because that is
    the most generous way to choose a rival.
    """
    days, unseen = scored_days(dev.studied), np.isnan(dev.scores[CHOSEN])
    best = {}
    for budget, limit in BUDGETS.items():
        tried = []
        for signal in signal_names(dev.rows):
            for sign in (1, -1):
                scores = np.where(unseen, np.nan, alone(dev.rows, signal, sign))
                at = threshold_for(dev.rows, days, scores, limit)
                use = in_use(dev.rows, days, scores, at)
                if use["false_per_100_days"] <= limit:
                    tried.append((use["caught_of_moved"], signal, sign, at))
        _, signal, sign, at = max(tried)
        best[budget] = (signal, sign, at)
    return best


def single_signals(
    dev: Development,
    rows: pl.DataFrame,
    studied: pl.DataFrame,
    best: dict[str, tuple[str, int, float]],
) -> dict:
    """Each winner on the newest dates, at the budget it won."""
    days, unseen = scored_days(dev.studied), np.isnan(dev.scores[CHOSEN])
    out = {}
    for budget, (signal, sign, at) in best.items():
        old = np.where(unseen, np.nan, alone(dev.rows, signal, sign))
        new = alone(rows, signal, sign)
        out[budget] = {
            "signal": signal,
            "sign": sign,
            "ranking": summary(rows, so_far(rows, new)),
            "development": in_use(dev.rows, days, old, at),
            **measured(rows, studied, new, at),
        }
    return out


def entrants(
    rows: pl.DataFrame,
    predict: Callable[[np.ndarray], np.ndarray],
    thresholds: dict[str, float],
    best: dict[str, tuple[str, int, float]],
) -> dict[str, dict[str, tuple[np.ndarray, float]]]:
    """Scores and thresholds of everybody who plays the whole months."""
    model = so_far(rows, predict(matrix(rows, signal_names(rows))))
    return {
        "model": {budget: (model, at) for budget, at in thresholds.items()},
        "alone": {
            budget: (alone(rows, signal, sign), at) for budget, (signal, sign, at) in best.items()
        },
        "rule": {"rule": (rows["rule"].to_numpy(), 1.0)},
    }


# --- the published kind of signals -----------------------------------------------------------


def published_signals(flow: Flow, second: int, start_ms: int = 0) -> dict[str, float]:
    """Slices of 25 seconds against the last seven hours, known when `second` is over."""
    now = second + 1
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
    began = start_ms // SECOND + now - SLICE
    hour, minute = began % DAY // HOUR, began % HOUR // MINUTE
    for name, value, turn in (("hour", hour, 24), ("minute", minute, 60)):
        out[f"{name}_sin"] = float(np.sin(2 * np.pi * value / turn))
        out[f"{name}_cos"] = float(np.cos(2 * np.pi * value / turn))
    return out


class _Describe:
    """Picklable, so that the worker processes can use it."""

    def __init__(self, data: Path) -> None:
        self.raw = data / "raw"

    def __call__(self, task: tuple[CoinDay, list[tuple[str, int, float]]]) -> list[dict]:
        day, cases = task
        flow, start = whole_flow(day, lambda p, d: load_trades(p, d, self.raw))
        return [
            {
                "id": name,
                "elapsed": elapsed,
                **published_signals(flow, int((ms - start) // SECOND + elapsed), start),
            }
            for name, ms, elapsed in cases
        ]


def described(rows: pl.DataFrame, data: Path) -> pl.DataFrame:
    """The published signals of every row, computed once per version of this file and of the rows."""
    recipe = Path(__file__).read_bytes() + str(rows["id"].hash().sum()).encode()
    done = data / f"published-signals-{hashlib.sha256(recipe).hexdigest()[:12]}.parquet"
    if not done.exists():
        cases: dict[tuple, list] = {}
        for r in rows.select("symbol", "day", "id", "opened_ms", "elapsed").iter_rows():
            cases.setdefault(r[:2], []).append(r[2:])
        tasks = [(CoinDay(s, d, None, ""), found) for (s, d), found in cases.items()]
        with ProcessPoolExecutor(READERS) as pool:
            told = [r for part in pool.map(_Describe(data), tasks, chunksize=8) for r in part]
        pl.DataFrame(told).write_parquet(done)
    return pl.read_parquet(done)


def _forest() -> RandomForestClassifier:
    """The settings of the paper."""
    return RandomForestClassifier(
        200, max_depth=5, random_state=1, n_jobs=WORKERS, class_weight="balanced"
    )


def published(dev: Development, rows: pl.DataFrame, studied: pl.DataFrame, data: Path) -> dict:
    """Their signals and their model on these cases, with and without the four of the clock."""
    told = described(pl.concat([dev.rows, rows]), data)
    everything = [c for c in told.columns if c not in ("id", "elapsed")]
    old, new = (
        t.select("id", "elapsed", "day", "pump").join(
            told, on=["id", "elapsed"], how="left", maintain_order="left"
        )
        for t in (dev.rows, rows)
    )
    out = {}
    for key, names in (
        ("published", [c for c in everything if c not in CLOCK]),
        ("published and the clock", everything),
    ):
        before = so_far(dev.rows, forward_scores(old, names, _forest))
        model = _forest().fit(matrix(old, names), pumps(old))
        after = so_far(rows, model.predict_proba(matrix(new, names))[:, 1])
        out[key] = {
            **summary(rows, after),
            "in_use": _as_the_model(dev, rows, studied, before, after),
        }
    return out


def with_the_clock(
    dev: Development, rows: pl.DataFrame, studied: pl.DataFrame, scores: dict[str, np.ndarray]
) -> dict:
    """The model of this project, allowed to look at the clock too."""
    return {
        **summary(rows, scores[WITH_CLOCK]),
        "in_use": _as_the_model(dev, rows, studied, dev.scores[WITH_CLOCK], scores[WITH_CLOCK]),
    }


def everybody(
    dev: Development,
    rows: pl.DataFrame,
    studied: pl.DataFrame,
    scores: dict[str, np.ndarray],
    best: dict[str, tuple[str, int, float]],
    data: Path,
) -> dict:
    return {
        "alone": single_signals(dev, rows, studied, best),
        "rule": measured(rows, studied, scores[RULE], 1.0),
        "model and the clock": with_the_clock(dev, rows, studied, scores),
        **published(dev, rows, studied, data),
    }
