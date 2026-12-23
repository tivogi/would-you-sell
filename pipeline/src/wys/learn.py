"""Trains the model that tells a pump from an ordinary sharp rise.

Time only moves forward here: every score comes from a model that had seen nothing later than a
week before that day. There is no random split and no resampling of rare cases.
"""

import itertools
import os
from collections.abc import Callable, Iterator
from datetime import date, timedelta

import lightgbm as lgb
import numpy as np
import polars as pl
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import QuantileTransformer

from wys.corpus import EMBARGO_DAYS, TEST_FROM

LABELS = ("id", "symbol", "day", "source", "opened_ms", "pump", "rule")
CLOCK = ("from_half_hour",)  # measured apart: it knows when groups act, not what a pump is
STEPS = (
    date(2018, 9, 1),
    date(2019, 2, 1),
    date(2019, 6, 1),
    date(2019, 10, 1),
    date(2020, 3, 1),
    TEST_FROM,
)
WORKERS = max(1, (os.cpu_count() or 2) // 2)


def signal_names(rows: pl.DataFrame, clock: bool = False) -> list[str]:
    left_out = set(LABELS) if clock else {*LABELS, *CLOCK}
    return [c for c in rows.columns if c not in left_out]


def matrix(rows: pl.DataFrame, names: list[str]) -> np.ndarray:
    return np.nan_to_num(rows.select(names).to_numpy().astype(float), posinf=0, neginf=0)


def boosted():
    return lgb.LGBMClassifier(
        n_estimators=250, learning_rate=0.03, num_leaves=7, min_child_samples=60,
        subsample=0.7, subsample_freq=1, colsample_bytree=0.4, reg_lambda=10,
        class_weight="balanced", random_state=0, n_jobs=WORKERS, verbose=-1,
    )  # fmt: skip


def trees():
    return ExtraTreesClassifier(
        400, min_samples_leaf=8, max_features=0.3, class_weight="balanced",
        random_state=0, n_jobs=WORKERS,
    )  # fmt: skip


def linear():
    return make_pipeline(
        QuantileTransformer(n_quantiles=200, output_distribution="normal", random_state=0),
        LogisticRegression(alpha=30, class_weight="balanced", max_iter=2000),
    )


class Blend:
    """Average of three models that fail in different ways."""

    def fit(self, x: np.ndarray, y: np.ndarray) -> "Blend":
        self.parts = [make().fit(x, y) for make in (boosted, trees, linear)]
        return self

    def predict_proba(self, x: np.ndarray) -> np.ndarray:
        return np.mean([p.predict_proba(x) for p in self.parts], axis=0)


CANDIDATES: dict[str, Callable] = {
    "LightGBM": boosted,
    "Extra trees": trees,
    "Logistic regression": linear,
    "Blend of the three": Blend,
}


def walk_forward(
    days: np.ndarray, steps: tuple[date, ...] = STEPS
) -> Iterator[tuple[np.ndarray, np.ndarray]]:
    """Masks for training and scoring. Training stops a week before scoring begins."""
    for start, stop in itertools.pairwise(steps):
        past = days < np.datetime64(start - timedelta(days=EMBARGO_DAYS))
        yield past, (days >= np.datetime64(start)) & (days < np.datetime64(stop))


def forward_scores(rows: pl.DataFrame, names: list[str], make: Callable) -> np.ndarray:
    """Score of every row from a model that only knew the past. NaN before the first step."""
    x, y, days = matrix(rows, names), pumps(rows), rows["day"].to_numpy()
    scores = np.full(len(y), np.nan)
    for past, now in walk_forward(days):
        scores[now] = make().fit(x[past], y[past]).predict_proba(x[now])[:, 1]
    return scores


def so_far(rows: pl.DataFrame, scores: np.ndarray) -> np.ndarray:
    """Highest score since the opening. An alarm that rang stays rung."""
    return (
        rows.select("id", "elapsed")
        .with_columns(score=pl.Series(scores))
        .with_columns(pl.col("score").sort_by("elapsed").cum_max().over("id"))["score"]
        .to_numpy()
    )


def calibrator(scores: np.ndarray, truth: np.ndarray) -> IsotonicRegression:
    known = ~np.isnan(scores)
    return IsotonicRegression(out_of_bounds="clip").fit(scores[known], truth[known])


def pumps(rows: pl.DataFrame) -> np.ndarray:
    return rows["pump"].to_numpy().astype(int)
