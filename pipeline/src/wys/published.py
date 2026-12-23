"""The published method on its own published features, to know what a good score looks like.

La Morgia, Mei, Sassi and Stefa (2020), doi.org/10.1109/ICCCN49398.2020.9209660.
"""

import io
from datetime import timedelta

import numpy as np
import polars as pl
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import f1_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import StratifiedKFold

from wys.learn import WORKERS

FEATURES_URL = (
    "https://raw.githubusercontent.com/SystemsLab-Sapienza/"
    "pump-and-dump-dataset/{ref}/labeled_features/features_25S.csv.gz"
)
OLDEST = 0.7  # share of pumps, by date, used for training in the split by date


def compare(body: bytes) -> list[dict]:
    rows = pl.read_csv(io.BytesIO(body), try_parse_dates=True)
    signals = [c for c in rows.columns if c.startswith(("std", "avg", "hour", "minute"))]
    x, truth = rows.select(signals).to_numpy(), rows["gt"].to_numpy().astype(int)

    folds = np.empty(len(truth))
    for past, now in StratifiedKFold(5).split(x, truth):
        folds[now] = _forest().fit(x[past], truth[past]).predict_proba(x[now])[:, 1]

    first = rows.group_by("pump_index").agg(pl.col("date").min().alias("first")).sort("first")
    border = first["first"][int(first.height * OLDEST)]
    late = rows.join(first, on="pump_index", how="left", maintain_order="left")["first"] >= border
    late = late.to_numpy()
    early = (rows["date"] < border - timedelta(days=7)).to_numpy()
    by_date = _forest().fit(x[early], truth[early]).predict_proba(x[late])[:, 1]
    return [
        {"split": "Their five folds, dates mixed", **_scores(truth, folds)},
        {"split": "Oldest 70% to train, newest 30% to test", **_scores(truth[late], by_date)},
    ]


def _forest() -> RandomForestClassifier:
    return RandomForestClassifier(200, max_depth=5, random_state=1, n_jobs=WORKERS)


def _scores(truth: np.ndarray, scores: np.ndarray) -> dict[str, float]:
    said = scores > 0.5
    return {
        "pumps": int(truth.sum()),
        "precision": float(precision_score(truth, said)),
        "recall": float(recall_score(truth, said)),
        "f1": float(f1_score(truth, said)),
        "roc_auc": float(roc_auc_score(truth, scores)),
    }
