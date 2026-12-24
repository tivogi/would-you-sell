"""Writes docs/EVALUATION.md, docs/evaluation.json and two figures. No number is typed by hand."""

import json
from pathlib import Path

import numpy as np
import polars as pl

from wys.charts import trade_off
from wys.measure import brier, calibration, first_alarms, in_use
from wys.prose import markdown
from wys.rivals import alone
from wys.study import (
    CHOSEN,
    RULE,
    Development,
    at_main,
    by_moment,
    scored_days,
    summary,
)

LIMIT = 25  # false alarms per 100 days shown in the figure
SIZES = ((0.0, 0.05), (0.05, 0.10), (0.10, 0.30), (0.30, np.inf))


def developed(dev: Development) -> dict:
    """What was known before opening the newest dates."""
    days = scored_days(dev.studied)
    return {
        "scores": {k: summary(dev.rows, s) for k, s in dev.scores.items()},
        "in_use": {
            b: in_use(dev.rows, days, dev.scores[CHOSEN], t) for b, t in dev.thresholds.items()
        },
        "days": [str(days["day"].min()), str(days["day"].max())],
    }


def final(
    dev: Development,
    rows: pl.DataFrame,
    studied: pl.DataFrame,
    scores: dict[str, np.ndarray],
    checks: dict,
) -> dict:
    truth, values, _ = at_main(rows, scores[CHOSEN])
    chance = dev.calibrate.predict(values)
    quick = first_alarms(rows, scores[CHOSEN], dev.thresholds["quick"]).filter("pump")
    announced = studied.filter(pl.col("gain").is_not_null())
    found = announced.join(quick.select("symbol", "day"), on=["symbol", "day"], how="semi")

    def share(where: pl.Expr) -> dict:
        total = announced.filter(where).height
        return {"pumps": total, "caught": found.filter(where).height}

    gain = pl.col("gain")
    return {
        "days": [str(studied["day"].min()), str(studied["day"].max())],
        "scores": {k: summary(rows, s) for k, s in scores.items()},
        "by_moment": {k: by_moment(rows, s) for k, s in scores.items()},
        "in_use": {
            **{b: in_use(rows, studied, scores[CHOSEN], t) for b, t in dev.thresholds.items()},
        },
        "by_size": [
            {"from": lo, "to": hi, **share((gain >= lo) & (gain < hi))} for lo, hi in SIZES
        ],
        "by_source": {s: share(pl.col("source") == s) for s in ("sapienza", "ardia")},
        "brier": brier(truth, chance),
        "brier_of_guessing_the_average": brier(truth, np.full(truth.size, truth.mean())),
        "calibration": calibration(truth, chance),
        "placebo": checks,
    }


def curve(
    rows: pl.DataFrame, studied: pl.DataFrame, scores: np.ndarray
) -> list[tuple[float, float]]:
    """Every useful threshold, from strict to loose."""
    points = {(0.0, 0.0)}
    for threshold in np.quantile(np.unique(scores), np.linspace(0, 1, 160)):
        r = in_use(rows, studied, scores, float(threshold))
        points.add((r["false_per_100_days"], r["caught_of_moved"]))
    best, out = 0.0, []
    for wrong, caught in sorted(points):
        best = max(best, caught)
        out.append((wrong, best))
    return out


def figure(
    rows: pl.DataFrame, studied: pl.DataFrame, scores: dict, result: dict, more: dict
) -> str:
    use, one = result["in_use"], more["rivals"]["alone"]["careful"]
    return trade_off(
        {
            "Learned model": curve(rows, studied, scores[CHOSEN]),
            "One signal alone": curve(rows, studied, alone(rows, one["signal"], one["sign"])),
            "Fixed rule": curve(rows, studied, scores[RULE]),
        },
        {
            "Learned model": [_point(use["careful"]), _point(use["quick"])],
            "One signal alone": [_point(one)],
            "Fixed rule": [_point(more["rivals"]["rule"])],
        },
        LIMIT,
    )


def _point(r: dict) -> tuple[float, float]:
    return r["false_per_100_days"], r["caught_of_moved"]


def mistakes(
    rows: pl.DataFrame, studied: pl.DataFrame, scores: np.ndarray, threshold: float
) -> pl.DataFrame:
    """The three most confident false alarms and the two largest pumps missed."""
    alarms = first_alarms(rows, scores, threshold)
    wrong = alarms.filter(~pl.col("pump")).sort("score", descending=True).unique(
        ["symbol", "day"], keep="first", maintain_order=True
    ).head(3)  # fmt: skip
    opened = rows.filter(pl.col("pump")).unique("id").select("symbol", "day", "opened_ms")
    missed = (
        studied.filter(pl.col("gain").is_not_null())
        .join(alarms.filter("pump"), on=["symbol", "day"], how="anti")
        .join(opened, on=["symbol", "day"])
        .sort("gain", descending=True)
        .head(2)
    )
    columns = ("symbol", "day", "opened_ms")
    return pl.concat(
        [
            wrong.select(columns).with_columns(kind=pl.lit("False alarm")),
            missed.select(columns).with_columns(kind=pl.lit("Missed pump")),
        ]
    )


def as_json(value: object) -> str:
    def tidy(v):
        if isinstance(v, dict):
            return {k: tidy(x) for k, x in v.items()}
        if isinstance(v, list | tuple):
            return [tidy(x) for x in v]
        if isinstance(v, float):
            return None if not np.isfinite(v) else round(v, 4)
        return v

    return json.dumps(tidy(value), indent=1) + "\n"


def write(folder: Path, result: dict, commit: str, trade: str, errors: str) -> None:
    (folder / "img").mkdir(parents=True, exist_ok=True)
    numbers = as_json({"commit": commit, **result})
    for name, text in (
        ("evaluation.json", numbers),
        ("EVALUATION.md", markdown(json.loads(numbers))),
        ("img/trade-off.svg", trade),
        ("img/errors.svg", errors),
    ):
        (folder / name).write_text(text, "utf-8", newline="\n")
