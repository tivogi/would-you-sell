"""Writes docs/EVALUATION.md, docs/evaluation.json and two figures. No number is typed by hand."""

import json
from pathlib import Path

import numpy as np
import polars as pl

from wys.charts import trade_off
from wys.measure import brier, calibration, first_alarms, in_use
from wys.second import BUY_AFTER, one_number
from wys.study import (
    BUDGETS,
    CHOSEN,
    FAMILIES,
    MAIN_MOMENT,
    RULE,
    SHUFFLES,
    WITH_CLOCK,
    Development,
    at_main,
    by_moment,
    scored_days,
    summary,
)

PAPER_F1 = 0.945  # table 3 of the paper: random forest, slices of 25 seconds, five folds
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


def figure(
    rows: pl.DataFrame, studied: pl.DataFrame, scores: dict, result: dict, more: dict
) -> str:
    use, one = result["in_use"], more["one_number"]["in_use"]
    return trade_off(
        {
            "Learned model": curve(rows, studied, scores[CHOSEN]),
            "One number: volume": curve(rows, studied, one_number(rows)),
            "Fixed rule": curve(rows, studied, scores[RULE]),
        },
        {
            "Learned model": [_point(use["careful"]), _point(use["quick"])],
            "One number: volume": [_point(one["careful"]), _point(one["quick"])],
            "Fixed rule": [_point(use["rule"])],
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


def _table(head: list[str], rows: list[list[str]]) -> list[str]:
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    return [*lines, *("| " + " | ".join(r) + " |" for r in rows), ""]


def _span(low: float, high: float, form: str = ".0%") -> str:
    return f"{low:{form}} to {high:{form}}"


def markdown(result: dict) -> str:
    parts = (_result, _market, _moments, _sizes, _exits, _seconds, _chance, _cheating, _choice)
    lines = [
        "# Evaluation",
        "",
        (
            f"Written by `uv run --group model wys evaluate --open-test` at commit "
            f"`{result['commit']}`. No number here is typed by hand: all of them live in "
            "[evaluation.json](evaluation.json)."
        ),
        "",
    ]
    for part in (*parts, _others, _limits):
        lines += part(result)
    return "\n".join(lines)


def _result(result: dict) -> list[str]:
    new, more = result["newest"], result["second"]
    use, wide, one = new["in_use"], more["intervals"], more["one_number"]
    main, rule = new["scores"][CHOSEN], new["scores"][RULE]
    careful = use["careful"]
    rows = []
    for label, r, w in (
        ("**Model, strict**", careful, wide["careful"]),
        ("One number, strict", one["in_use"]["careful"], one["in_use"]["careful"]["interval"]),
        ("**Model, loose**", use["quick"], wide["quick"]),
        ("One number, loose", one["in_use"]["quick"], one["in_use"]["quick"]["interval"]),
        ("Fixed rule", use["rule"], wide["rule"]),
    ):
        rows.append(
            [
                label,
                f"{r['caught_of_moved']:.0%} ({_span(*w['caught_of_moved'])})",
                f"{r['false_per_100_days']:.1f} ({_span(*w['false_per_100_days'], '.1f')})",
                f"{r['caught_in_5s']:.0%}",
                f"{r['median_seconds']:.0f} s",
            ]
        )
    ranking = [
        [
            label,
            f"{r['roc_auc']:.3f} ({_span(*r['roc_auc_95'], '.3f')})",
            f"{r['pr_auc']:.3f} ({_span(*r['pr_auc_95'], '.3f')})",
        ]
        for label, r in (
            ("**Model**", main),
            ("One number", one),
            ("Published kind of signals", more["published_signals"]),
            ("Fixed rule", rule),
        )
    ]
    return [
        "## Result",
        "",
        (
            f"With a threshold that raises **{careful['false_per_100_days']:.1f} false alarms per "
            f"100 days of one coin, the model catches {careful['caught_of_moved']:.0%}** of the "
            f"announced pumps that moved the price 5% or more, half of them within "
            f"{careful['median_seconds']:.0f} seconds. Measured on {main['pumps']} pumps and "
            f"{main['ordinary']} ordinary rises from {new['days'][0]} to {new['days'][1]}, dates "
            "that did not build or tune anything."
        ),
        "",
        "![Pumps caught by false alarms allowed](img/trade-off.svg)",
        "",
        *_table(
            ["", "Pumps caught", "False alarms per 100 coin-days", "Within 5 s", "Median wait"],
            rows,
        ),
        (
            f'"One number" is the value traded in the last {MAIN_MOMENT} seconds against what is '
            "usual for that coin, with nothing learned. Its two thresholds were set like the ones "
            f"of the model: on development dates, for budgets of {BUDGETS['careful']:.0f} and "
            f"{BUDGETS['quick']:.0f} false alarms. The fixed rule is the one this project started "
            "with. Intervals are 95%, resampling whole days."
        ),
        "",
        f"How well each one ranks the same cases, {MAIN_MOMENT} seconds after the start:",
        "",
        *_table(["", "ROC-AUC", "PR-AUC"], ranking),
        (
            f"**ROC-AUC flatters every detector here.** Volume alone already ranks these cases at "
            f"{one['roc_auc']:.3f}, so {main['roc_auc']:.3f} says little by itself. What the model "
            "earns is in the first table, where a person would use it: more pumps for fewer false "
            "alarms, and more of them within five seconds."
        ),
        "",
        (
            f"PR-AUC depends on how common pumps are. Here they are "
            f"{main['pumps'] / (main['pumps'] + main['ordinary']):.0%} of the cases, far more than "
            "in a real market. The next section has the real proportion."
        ),
        "",
    ]


def _market(result: dict) -> list[str]:
    m = result["second"]["market"]
    rows = []
    for label, key in (("Strict", "careful"), ("Loose", "quick")):
        r = m["in_use"][key]
        rows.append(
            [
                label,
                f"{r['alarms']}",
                f"{r['per_day']:.1f}",
                f"{r['listed']} ({r['precision']:.0%}, {_span(*r['precision_95'])})",
                f"{r['unlisted_per_100_coin_days']:.1f}",
            ]
        )
    strict, everyone = m["in_use"]["careful"], m["among_all"]
    unlisted = [a for a in strict["each"] if not a["listed"]]
    on_time = sum(a["near_half_hour"] for a in unlisted)
    expected = everyone["near_half_hour"] * len(unlisted)
    return [
        "## A whole month of the whole market",
        "",
        (
            f"The sample above is chosen, so it cannot say how many alarms would be true. This can: "
            f"every pair against bitcoin on Binance during {m['month']}, {m['coins']} coins and "
            f"{m['coin_days']:,} days of one coin, with {m['rises']:,} sharp rises. The model and "
            "the thresholds are the same."
        ),
        "",
        *_table(
            [
                "Threshold",
                "Alarms",
                "Per day",
                "On either list",
                "Unlisted, per 100 coin-days",
            ],
            rows,
        ),
        (
            f"**{strict['precision']:.0%} of the strict alarms match a known announcement.** That is "
            f"the lower bound, because no list is complete. They include {strict['worked_caught']} "
            f"of the {m['worked']} pumps that the lists call successful that month."
        ),
        "",
        (
            f"**The clock says the lists miss some.** Groups act on the hour or the half hour. Of "
            f"the {len(unlisted)} strict alarms on neither list, {on_time} opened within two "
            f"minutes of one. Among all the sharp rises of the month the share is "
            f"{everyone['near_half_hour']:.0%}, so {expected:.0f} would be expected. The model never "
            "sees the clock. Some of them are probably pumps nobody recorded, but this cannot prove "
            "which, so all of them count as wrong."
        ),
        "",
        (
            "**The shape says nothing.** The plan was to use it as a second hint: a peak within five "
            "minutes, and half of the climb given back half an hour later. "
            f"{strict['pump_shaped'] / strict['alarms']:.0%} of the strict alarms have it, and so do "
            f"{everyone['pump_shaped']:.0%} of all sharp rises. In these markets most rises end like "
            "that, with a group behind them or without one."
        ),
        "",
        (
            "Every alarm is in [evaluation.json](evaluation.json) with its coin and its second, to "
            "be checked one by one."
        ),
        "",
    ]


def _moments(result: dict) -> list[str]:
    new = result["newest"]
    rows = [
        [f"{m['moment']}", *(f"{x[k]:.3f}" for x in (m, r) for k in ("roc_auc", "pr_auc"))]
        for m, r in zip(new["by_moment"][CHOSEN], new["by_moment"][RULE], strict=True)
    ]
    return [
        "## At each moment",
        "",
        "Highest score since the rise began, so an alarm that rang stays rung.",
        "",
        *_table(
            [
                "Seconds after the start",
                "Model ROC-AUC",
                "Model PR-AUC",
                "Rule ROC-AUC",
                "Rule PR-AUC",
            ],
            rows,
        ),
    ]


def _sizes(result: dict) -> list[str]:
    new, failed = result["newest"], result["second"]["failed"]
    quick = new["in_use"]["quick"]
    rows = []
    for size in new["by_size"]:
        upper = f"to {size['to']:.0%}" if size["to"] else "or more"
        share = f"{size['caught'] / size['pumps']:.0%}" if size["pumps"] else "none"
        rows.append([f"{size['from']:.0%} {upper}", f"{size['pumps']}", share])
    first, second = new["by_source"]["sapienza"], new["by_source"]["ardia"]
    return [
        "## Small pumps and announcements that failed",
        "",
        (
            f"With the loose threshold, over the {quick['announced']} pumps of the newest dates that "
            "the lists call successful. Rises that never opened a case count as missed."
        ),
        "",
        *_table(["Rise after the announcement", "Pumps", "Caught"], rows),
        (
            f"By list: {first['caught']} of {first['pumps']} from La Sapienza and "
            f"{second['caught']} of {second['pumps']} from Ardia and Bluteau."
        ),
        "",
        (
            f"Most announcements fail. Of the {failed['studied']} that the second list marks as "
            f"failed in those dates, {failed['rose_5']} rose 5% or more anyway, {failed['opened']} "
            f"opened a case, and the model raised the alarm in {failed['alarmed']['careful']} with "
            f"the strict threshold and in {failed['alarmed']['quick']} with the loose one. They are "
            "not in the other tables: somebody called them, but nobody came."
        ),
        "",
    ]


def _exits(result: dict) -> list[str]:
    ways = result["second"]["exits"]
    rows = [
        [
            w["way"].capitalize(),
            f"{w['never_bought']}" if w["never_bought"] else "",
            f"{w['median']:.2f}",
            f"{w['mean']:.2f}",
            f"{w['losing']:.0%}",
            f"{w['worst_tenth']:.2f}",
        ]
        for w in ways
    ]
    detector = {w["way"]: w for w in ways}
    careful, wait = detector["detector, careful"], detector["30 seconds"]
    return [
        "## Is the alarm good advice?",
        "",
        (
            f"In each of those {careful['pumps']} pumps somebody buys {BUY_AFTER} seconds after the "
            "start, and every sale takes one second. The result is what $1 became, without fees."
        ),
        "",
        *_table(
            ["Sell after", "Never bought", "Median", "Mean", "Lost money", "Worst tenth"], rows
        ),
        (
            f"**It avoids losses and gives up gains.** Often it rings before the purchase, so there is "
            f"nothing to sell. It loses money in {careful['losing']:.0%} of the pumps against "
            f"{wait['losing']:.0%} for selling at 30 seconds, and it earns less on average "
            f"({careful['mean']:.2f} against {wait['mean']:.2f}), because it leaves while the price "
            "is still climbing."
        ),
        "",
    ]


def _seconds(result: dict) -> list[str]:
    s = result["second"]["seconds"]
    rows = [
        [
            f"{r['delay']} s",
            f"{r['median']:.3f} ({_span(*r['median_95'], '.3f')})",
            f"{r['losing']:.0%} ({_span(*r['losing_95'])})",
        ]
        for r in s["rows"]
    ]
    return [
        "## What a few seconds cost",
        "",
        (
            f"The list of announcements gives minutes, not seconds, and in "
            f"{s['moved_before_the_minute']:.0%} of the {s['pumps']} pumps the price had already "
            "moved before its minute began. So this table counts from the first second in which the "
            "price was 3% above normal. The result is what $1 became fifteen minutes later."
        ),
        "",
        *_table(["Bought after", "Median", "Lost money"], rows),
        (
            "`wys late` prints the same table counted from the announced minute. There the losses "
            'look smaller, because a purchase "at 5 seconds" is sometimes made before the move.'
        ),
        "",
    ]


def _chance(result: dict) -> list[str]:
    new = result["newest"]
    rows = [
        [
            _span(c["from"], c["to"]),
            f"{c['cases']}",
            f"{c['said']:.0%}" if c["cases"] else "none",
            f"{c['was']:.0%}" if c["cases"] else "none",
        ]
        for c in new["calibration"]
    ]
    return [
        "## Can the probability be believed?",
        "",
        (
            f"Brier score {new['brier']:.3f}, against {new['brier_of_guessing_the_average']:.3f} for "
            "always answering the average. It holds for this sample, not for a live market, where "
            "pumps are rarer and every probability should be lower."
        ),
        "",
        *_table(["Chance given", "Cases", "Said, on average", "Were pumps"], rows),
    ]


def _cheating(result: dict) -> list[str]:
    placebo = result["newest"]["placebo"]
    low, middle, high = placebo["shuffled_roc_auc"]
    return [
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
            f"- **Shuffled answers.** Trained {SHUFFLES} times on labels in random order, it scores "
            f"{middle:.2f} on average, from {low:.2f} to {high:.2f}. Guessing is 0.50. One shuffle "
            "can land far from it, because most signals rise and fall together: whatever side it "
            "takes by chance, it takes with all of them."
        ),
        "",
        (
            "Every signal is also recomputed with the future replaced by nonsense "
            "([test_signals.py](../pipeline/tests/test_signals.py)). None of them may change."
        ),
        "",
    ]


def _choice(result: dict) -> list[str]:
    dev, new = result["development"], result["newest"]
    removed = {f"without {f}" for f in FAMILIES}
    compared = [
        [label, f"{r['roc_auc']:.3f}", f"{r['pr_auc']:.3f}"]
        for label, r in dev["scores"].items()
        if label not in removed
    ]
    families = [
        [
            f.capitalize(),
            *(f"{dev['scores'][f'without {f}'][k]:.3f}" for k in ("roc_auc", "pr_auc")),
        ]
        for f in FAMILIES
    ]
    clock = new["scores"][WITH_CLOCK]
    return [
        "## How it was chosen",
        "",
        (
            f"Only with dates before {result['test_from']}. Each score comes from a model trained on "
            "what happened at least a week earlier (walk-forward, five steps, one-week embargo). "
            f"Cases run from {dev['days'][0]} to {dev['days'][1]}."
        ),
        "",
        *_table(["Development only", "ROC-AUC", "PR-AUC"], compared),
        "What each kind of signal is worth, removing one at a time from the chosen model:",
        "",
        *_table(["Removed", "ROC-AUC", "PR-AUC"], families),
        (
            f"**The clock.** Groups like to act on the hour. Adding the distance to the nearest half "
            f"hour gives {clock['roc_auc']:.3f} on the newest dates. It is not the headline because "
            "it learns a habit of these groups, which costs them nothing to change."
        ),
        "",
    ]


def _others(result: dict) -> list[str]:
    rows = [
        [r["split"], f"{r['pumps']}", *(f"{r[k]:.3f}" for k in ("precision", "recall", "f1"))]
        + [f"{r['roc_auc']:.4f}"]
        for r in result["published"]
    ]
    return [
        "## Against published work",
        "",
        (
            "[La Morgia et al. (2023)](https://doi.org/10.1145/3561300) classify every 25-second "
            "slice of the days around a pump, and publish their features. Their method, run here on "
            "their data:"
        ),
        "",
        *_table(["Split", "Pumps", "Precision", "Recall", "F1", "ROC-AUC"], rows),
        (
            f"The paper reports an F1 of {PAPER_F1:.3f} with five folds, and this rerun stays "
            f"{PAPER_F1 - result['published'][0]['f1']:.3f} below. The features and the settings of "
            "the forest are theirs; the folds and the library version may not be."
        ),
        "",
        (
            "Their ROC-AUC is almost 1 because nearly every slice is quiet, so it is not comparable "
            'with this report. The fair comparison is the row "Published kind of signals" of the '
            "second table: their kind of features and their kind of model on our cases, where every "
            "case is a sharp rise. What is new here is that comparison, the split by date with a "
            "week in between, and the replay of a whole market."
        ),
        "",
    ]


def _limits(result: dict) -> list[str]:
    return [
        "## What to keep in mind",
        "",
        (
            "- **Some questions came after the first look at these dates.** The model, its signals "
            "and its thresholds did not change since then. "
            "[EVALUATION-ADDENDUM.md](EVALUATION-ADDENDUM.md) says which questions, and was "
            "committed before running them."
        ),
        (
            "- An ordinary day is one without a known announcement within a week. Some are probably "
            "pumps nobody listed. See [ERRORS.md](ERRORS.md)."
        ),
        (
            "- Ardia and Bluteau call an announcement successful when volume jumps. That favours "
            "detectors that watch volume, and the one-number baseline most of all."
        ),
        "- One exchange, pairs against bitcoin, 2018 to 2022.",
        "- Trades are historical files. Live, the delay of the connection would be added.",
        "",
    ]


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
