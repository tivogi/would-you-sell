"""Writes docs/EVALUATION.md, docs/evaluation.json and two figures. No number is typed by hand."""

import json
from pathlib import Path

import numpy as np
import polars as pl

from wys.charts import trade_off
from wys.measure import brier, calibration, first_alarms, in_use
from wys.study import (
    BUDGETS,
    CHOSEN,
    FAMILIES,
    MAIN_MOMENT,
    RULE,
    WITH_CLOCK,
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
            "rule": in_use(rows, studied, scores[RULE], 1.0),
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


def figure(rows: pl.DataFrame, studied: pl.DataFrame, scores: dict, result: dict) -> str:
    use = result["in_use"]
    return trade_off(
        {
            "Learned model": curve(rows, studied, scores[CHOSEN]),
            "Fixed rule": curve(rows, studied, scores[RULE]),
        },
        {
            "Learned model": (use["quick"]["false_per_100_days"], use["quick"]["caught_of_moved"]),
            "Fixed rule": (use["rule"]["false_per_100_days"], use["rule"]["caught_of_moved"]),
        },
        LIMIT,
    )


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


def markdown(result: dict) -> str:
    dev, new, published = result["development"], result["newest"], result["published"]
    main, rule, use = new["scores"][CHOSEN], new["scores"][RULE], new["in_use"]
    low, high = main["roc_auc_95"]
    quick, careful, fixed = use["quick"], use["careful"], use["rule"]
    lines = [
        "# Evaluation",
        "",
        (
            f"Written by `uv run --group model wys evaluate --open-test` at commit `{result['commit']}`. "
            "Every number also lives in [evaluation.json](evaluation.json)."
        ),
        "",
        "## Result",
        "",
        (
            f"**ROC-AUC {main['roc_auc']:.3f}** (95% interval {low:.3f} to {high:.3f}) at telling a "
            f"coordinated pump from an ordinary sharp rise, {MAIN_MOMENT} seconds after it starts. "
            f"Measured on {main['pumps']} pumps and {main['ordinary']} ordinary rises from "
            f"{new['days'][0]} to {new['days'][1]}, dates that were never used to build or tune "
            f"anything. The fixed rule it replaces scores {rule['roc_auc']:.3f}."
        ),
        "",
        (
            "The comparison is hard on purpose. Every case, pump or not, is a price that has just "
            "broken its ten-minute high by 1% or more with unusual volume. Quiet seconds are left "
            "out: including them pushes any detector close to 1 without making it better."
        ),
        "",
        "## At each moment",
        "",
        "Highest score since the rise began, so an alarm that rang stays rung.",
        "",
        "| Seconds after the start | Model ROC-AUC | Model PR-AUC | Rule ROC-AUC | Rule PR-AUC |",
        "|---|---|---|---|---|",
    ]
    for m, r in zip(new["by_moment"][CHOSEN], new["by_moment"][RULE], strict=True):
        lines.append(
            f"| {m['moment']} | {m['roc_auc']:.3f} | {m['pr_auc']:.3f} | {r['roc_auc']:.3f} | "
            f"{r['pr_auc']:.3f} |"
        )
    lines += [
        "",
        (
            f"PR-AUC depends on how common pumps are in the sample. Here they are "
            f"{main['pumps'] / (main['pumps'] + main['ordinary']):.0%} of the cases. "
            "In a live market they would be far rarer."
        ),
        "",
        "## In use",
        "",
        "![Pumps caught by false alarms allowed](img/trade-off.svg)",
        "",
        (
            "Two thresholds were fixed during development, one per false-alarm budget. This is what "
            "they did on the newest dates."
        ),
        "",
        "| | Pumps caught | Caught within 5 s | Median wait | False alarms per 100 coin-days |",
        "|---|---|---|---|---|",
    ]
    for label, r in (
        (f"Model, budget of {BUDGETS['careful']:.0f}", careful),
        (f"Model, budget of {BUDGETS['quick']:.0f}", quick),
        ("Fixed rule", fixed),
    ):
        lines.append(
            f"| {label} | {r['caught_of_moved']:.0%} | {r['caught_in_5s']:.0%} | "
            f"{r['median_seconds']:.0f} s | {r['false_per_100_days']:.1f} |"
        )
    lines += [
        "",
        (
            f"Shares are over the {quick['moved']} announced pumps whose price rose 5% or more. Over "
            f"all {quick['announced']} announcements, including those that failed to move the price, "
            f"the model with a budget of {BUDGETS['quick']:.0f} catches "
            f"{quick['caught_of_announced']:.0%}. Rises that never opened a case count as missed."
        ),
        "",
        "| Rise after the announcement | Pumps | Caught |",
        "|---|---|---|",
    ]
    for size in new["by_size"]:
        upper = f"to {size['to']:.0%}" if size["to"] else "or more"
        share = f"{size['caught'] / size['pumps']:.0%}" if size["pumps"] else "none"
        lines.append(f"| {size['from']:.0%} {upper} | {size['pumps']} | {share} |")
    first, second = new["by_source"]["sapienza"], new["by_source"]["ardia"]
    lines += [
        "",
        (
            f"By list: {first['caught']} of {first['pumps']} from La Sapienza and "
            f"{second['caught']} of {second['pumps']} from Ardia and Bluteau."
        ),
        "",
        "## Can the probability be believed?",
        "",
        (
            f"Brier score {new['brier']:.3f}, against {new['brier_of_guessing_the_average']:.3f} for "
            "always answering the average."
        ),
        "",
        "| Chance given | Cases | Said, on average | Were pumps |",
        "|---|---|---|---|",
    ]
    for c in new["calibration"]:
        told = f"{c['said']:.0%} | {c['was']:.0%}" if c["cases"] else "none | none"
        lines.append(f"| {c['from']:.0%} to {c['to']:.0%} | {c['cases']} | {told} |")
    placebo = new["placebo"]
    lines += [
        "",
        "## Is it cheating?",
        "",
        "Two checks that a detector with a hidden shortcut would fail.",
        "",
        (
            f"- **Same coins, same days, more than three hours before the pump.** With the looser "
            f"threshold it raises the alarm in {placebo['alarmed']} of {placebo['rises']} sharp "
            "rises. It has not learned which days or coins are suspicious."
        ),
        (
            f"- **Shuffled answers.** Trained on labels in random order, it scores "
            f"{placebo['shuffled_roc_auc']:.2f}, which is guessing."
        ),
        "",
        (
            "Every signal is also recomputed with the future replaced by nonsense "
            "(`tests/test_signals.py`). None of them may change."
        ),
        "",
        "## How it was chosen",
        "",
        (
            f"Only with dates before {result['test_from']}. Each score comes from a model trained on "
            "what happened at least a week earlier (walk-forward, five steps, one-week embargo). "
            f"Cases run from {dev['days'][0]} to {dev['days'][1]}."
        ),
        "",
        "| Development only | ROC-AUC | PR-AUC |",
        "|---|---|---|",
    ]
    removed = {f"without {f}" for f in FAMILIES}
    for label, r in dev["scores"].items():
        if label not in removed:
            lines.append(f"| {label} | {r['roc_auc']:.3f} | {r['pr_auc']:.3f} |")
    lines += [
        "",
        "What each kind of signal is worth, removing one at a time from the chosen model:",
        "",
        "| Removed | ROC-AUC | PR-AUC |",
        "|---|---|---|",
    ]
    for family in FAMILIES:
        r = dev["scores"][f"without {family}"]
        lines.append(f"| {family.capitalize()} | {r['roc_auc']:.3f} | {r['pr_auc']:.3f} |")
    clock = new["scores"][WITH_CLOCK]
    lines += [
        "",
        (
            f"**The clock.** Groups like to act on the hour. Adding the distance to the nearest half "
            f"hour gives {clock['roc_auc']:.3f} on the newest dates. It is not the headline because "
            "it learns a habit of these groups, which costs them nothing to change."
        ),
        "",
        "## Against published work",
        "",
        (
            "[La Morgia et al. (2020)](https://doi.org/10.1109/ICCCN49398.2020.9209660) classify "
            "every 25-second slice of the days around a pump, and publish their features. Their "
            "method, run here on their data:"
        ),
        "",
        "| Split | Pumps | Precision | Recall | F1 | ROC-AUC |",
        "|---|---|---|---|---|---|",
    ]
    for r in published:
        lines.append(
            f"| {r['split']} | {r['pumps']} | {r['precision']:.3f} | {r['recall']:.3f} | "
            f"{r['f1']:.3f} | {r['roc_auc']:.4f} |"
        )
    lines += [
        "",
        (
            "Their method holds when dates are kept apart. Its ROC-AUC is almost 1 because nearly "
            "every slice is quiet, and that is why it is not comparable with the headline above. "
            "Their labels were also corrected by hand, and ours were not."
        ),
        "",
        "## Limits",
        "",
        (
            "- An ordinary day is one without a known announcement within a week. Some are probably "
            "pumps nobody listed, so real precision may be higher than measured. "
            "See [ERRORS.md](ERRORS.md)."
        ),
        (
            "- Ardia and Bluteau call an announcement successful when volume jumps. That favours "
            "detectors that watch volume."
        ),
        "- One exchange, pairs against bitcoin, 2018 to 2022.",
        "- Trades are historical files. Live, the delay of the connection would be added.",
        "",
    ]
    return "\n".join(lines)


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
