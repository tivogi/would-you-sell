"""Scores a detector. Accuracy is never reported: almost every second is ordinary."""

from collections.abc import Callable

import numpy as np
import polars as pl
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score

ROUNDS = 1000
SAME_ALARM_MS = 30 * 60 * 1000  # alarms closer than this on one coin count as one


def ranking(truth: np.ndarray, scores: np.ndarray) -> dict[str, float]:
    return {
        "roc_auc": float(roc_auc_score(truth, scores)),
        "pr_auc": float(average_precision_score(truth, scores)),
    }


def interval(
    metric: Callable[[np.ndarray, np.ndarray], float],
    truth: np.ndarray,
    scores: np.ndarray,
    days: np.ndarray,
    seed: int = 0,
) -> tuple[float, float]:
    """95% interval from resampling whole days, because cases on one day are not independent."""
    rng = np.random.default_rng(seed)
    _, group = np.unique(days, return_inverse=True)
    members = [np.flatnonzero(group == g) for g in range(group.max() + 1)]
    values = []
    for _ in range(ROUNDS):
        pick = np.concatenate([members[g] for g in rng.integers(len(members), size=len(members))])
        if 0 < truth[pick].sum() < pick.size:
            values.append(metric(truth[pick], scores[pick]))
    low, high = np.percentile(values, [2.5, 97.5])
    return float(low), float(high)


def first_alarms(rows: pl.DataFrame, scores: np.ndarray, threshold: float) -> pl.DataFrame:
    """The first moment each opening crosses the threshold."""
    return (
        rows.select("id", "symbol", "day", "opened_ms", "pump", "elapsed")
        .with_columns(score=pl.Series(scores))
        .filter(pl.col("score").is_not_nan() & (pl.col("score") >= threshold))
        .sort("elapsed")
        .group_by("id", maintain_order=True)
        .first()
    )


def wrong_alarms(alarms: pl.DataFrame) -> pl.DataFrame:
    """Alarms on ordinary days. Those that ring together on one coin count once."""
    wrong = alarms.filter(~pl.col("pump")).sort("symbol", "opened_ms")
    apart = pl.col("opened_ms").diff().over("symbol")
    return wrong.filter(apart.is_null() | (apart > SAME_ALARM_MS))


def false_alarms(alarms: pl.DataFrame) -> int:
    return wrong_alarms(alarms).height


def in_use(
    rows: pl.DataFrame, studied: pl.DataFrame, scores: np.ndarray, threshold: float
) -> dict[str, float]:
    """What a person would live with: pumps caught, how soon, and how often it cries wolf."""
    alarms = first_alarms(rows, scores, threshold)
    caught = alarms.filter("pump")
    announced = studied.filter(pl.col("gain").is_not_null())
    moved = announced.filter(pl.col("gain") >= 0.05)
    ordinary_days = studied.filter(pl.col("gain").is_null()).height
    of_moved = caught.join(moved.select("symbol", "day"), on=["symbol", "day"], how="semi")
    wrong = false_alarms(alarms)
    return {
        "threshold": float(threshold),
        "announced": announced.height,
        "caught_of_announced": caught.height / announced.height,
        "moved": moved.height,
        "caught_of_moved": of_moved.height / moved.height,
        # A second is known once it is over: the one that begins at 5 s is known at 6 s.
        "caught_in_5s": of_moved.filter(pl.col("elapsed") + 1 <= 5).height / moved.height,
        "median_seconds": float(of_moved["elapsed"].median() or 0) + 1,
        "precision": caught.height / max(caught.height + wrong, 1),
        "ordinary_days": ordinary_days,
        "false_per_100_days": 100 * wrong / ordinary_days,
    }


def in_use_interval(
    rows: pl.DataFrame, studied: pl.DataFrame, scores: np.ndarray, threshold: float
) -> dict[str, tuple[float, float]]:
    """95% intervals of the pumps caught and of the false alarms, resampling whole days."""
    alarms = first_alarms(rows, scores, threshold)
    moved = studied.filter(pl.col("gain") >= 0.05).select("symbol", "day")
    caught = moved.join(alarms.filter("pump"), on=["symbol", "day"], how="semi")
    calm = studied.filter(pl.col("gain").is_null())
    days = studied["day"].unique().sort()

    def per_day(table: pl.DataFrame) -> np.ndarray:
        count = dict(table.group_by("day").len().iter_rows())
        return np.array([count.get(d, 0) for d in days], dtype=float)

    m, c, o, w = (per_day(t) for t in (moved, caught, calm, wrong_alarms(alarms)))
    pick = np.random.default_rng(0).integers(len(days), size=(ROUNDS, len(days)))
    shares = {
        "caught_of_moved": c[pick].sum(1) / np.maximum(m[pick].sum(1), 1),
        "false_per_100_days": 100 * w[pick].sum(1) / np.maximum(o[pick].sum(1), 1),
    }
    return {k: tuple(float(x) for x in np.percentile(v, [2.5, 97.5])) for k, v in shares.items()}


def threshold_for(
    rows: pl.DataFrame, studied: pl.DataFrame, scores: np.ndarray, per_100_days: float
) -> float:
    """Lowest threshold that keeps false alarms under the budget. Only for development data."""
    options = np.unique(scores[~np.isnan(scores)])
    low, high = 0, options.size - 1
    while low < high:
        middle = (low + high) // 2
        rate = in_use(rows, studied, scores, options[middle])["false_per_100_days"]
        low, high = (low, middle) if rate <= per_100_days else (middle + 1, high)
    return float(options[low])


RANGES = ((0.0, 0.1), (0.1, 0.5), (0.5, 0.9), (0.9, 1.0))


def calibration(truth: np.ndarray, probability: np.ndarray) -> list[dict]:
    """Of the cases given about p%, how many were pumps?"""
    out = []
    for low, high in RANGES:
        here = (probability >= low) & ((probability < high) | (high == 1.0))
        out.append(
            {
                "from": low,
                "to": high,
                "cases": int(here.sum()),
                "said": float(probability[here].mean()) if here.any() else None,
                "was": float(truth[here].mean()) if here.any() else None,
            }
        )
    return out


def brier(truth: np.ndarray, probability: np.ndarray) -> float:
    return float(brier_score_loss(truth, probability))
