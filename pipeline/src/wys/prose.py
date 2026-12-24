"""The words of docs/EVALUATION.md. Every number comes from the results, none is typed by hand."""

import numpy as np

from wys.second import BUY_AFTER
from wys.study import BUDGETS, CHOSEN, FAMILIES, MAIN_MOMENT, RULE, SHUFFLES

PAPER_F1 = 0.945  # table 3 of the paper: random forest, slices of 25 seconds, five folds
PAPER_LONG = (("ETH", 1276, 24), ("ALGO", 591, 19), ("BRD", 1156, 17))  # table 5: days, alarms
SAID = {  # the signals that have won the comparison of single signals, in words
    "value_vs_busiest_minute": (
        "the value traded in the last minute against the busiest minute of the day before"
    ),
    "trades_60s": "the number of trades in the last minute against the usual",
}
NAMES = {"careful": "strict", "quick": "loose"}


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


def _in_use_row(label: str, r: dict, wide: dict, dev: dict | None) -> list[str]:
    return [
        label,
        f"{dev['caught_of_moved']:.0%} at {dev['false_per_100_days']:.1f}" if dev else "not tuned",
        f"{r['caught_of_moved']:.0%} ({_span(*wide['caught_of_moved'])})",
        f"{r['false_per_100_days']:.1f} ({_span(*wide['false_per_100_days'], '.1f')})",
        f"{r['caught_in_5s']:.0%}",
        f"{r['median_seconds']:.0f} s",
    ]


IN_USE = [
    "",
    "Development, caught at false alarms",
    "Pumps caught",
    "False alarms per 100 coin-days",
    "Known within 5 s",
    "Median wait",
]


def _result(result: dict) -> list[str]:
    new, more = result["newest"], result["second"]
    use, wide, dev = new["in_use"], more["intervals"], result["development"]["in_use"]
    main, rivals = new["scores"][CHOSEN], more["rivals"]
    one, careful = rivals["alone"], use["careful"]
    rows, timed = [], []
    for budget, name in NAMES.items():
        other = rivals["published"]["in_use"][budget]
        rows += [
            _in_use_row(f"**Model, {name}**", use[budget], wide[budget], dev[budget]),
            _in_use_row(
                f"One signal, {name}",
                one[budget],
                one[budget]["interval"],
                one[budget]["development"],
            ),
            _in_use_row(
                f"Published signals, {name}", other, other["interval"], other["development"]
            ),
        ]
        for label, key in (
            ("Model", "model and the clock"),
            ("Published signals", "published and the clock"),
        ):
            r = rivals[key]["in_use"][budget]
            timed.append(
                _in_use_row(f"{label} and the clock, {name}", r, r["interval"], r["development"])
            )
    rows.append(_in_use_row("Fixed rule", rivals["rule"], rivals["rule"]["interval"], None))
    ranking = [
        [
            label,
            f"{r['roc_auc']:.3f} ({_span(*r['roc_auc_95'], '.3f')})",
            f"{r['pr_auc']:.3f} ({_span(*r['pr_auc_95'], '.3f')})",
        ]
        for label, r in (
            ("**Model**", main),
            ("One signal, the strict one", one["careful"]["ranking"]),
            ("One signal, the loose one", one["quick"]["ranking"]),
            ("Published signals", rivals["published"]),
            ("Fixed rule", new["scores"][RULE]),
            ("Model and the clock", rivals["model and the clock"]),
            ("Published signals and the clock", rivals["published and the clock"]),
        )
    ]
    ours, theirs = (
        rivals[k]["in_use"]["careful"] for k in ("model and the clock", "published and the clock")
    )
    return [
        "## Result",
        "",
        (
            f"With a threshold that raises **{careful['false_per_100_days']:.1f} false alarms per "
            f"100 days of one coin, the model catches {careful['caught_of_moved']:.0%}** of the "
            f"{careful['moved']} announced pumps that moved the price 5% or more, half of them "
            f"within {careful['median_seconds']:.0f} seconds. The pumps and {main['ordinary']:,} "
            f"ordinary rises go from {new['days'][0]} to {new['days'][1]}, dates that did not build "
            "or tune anything."
        ),
        "",
        "![Pumps caught by false alarms allowed](img/trade-off.svg)",
        "",
        *_table(IN_USE, rows),
        (
            '"One signal" is a fair rival: every signal the model reads was tried alone, in both '
            "directions, and the one that caught most pumps on development dates at each budget was "
            f"kept. At the strict budget it is {_said(one['careful'])}; at the loose one, "
            f'{_said(one["quick"])}. "Published signals" are explained [below](#against-published-'
            f"work). All thresholds come from development dates, for budgets of "
            f"{BUDGETS['careful']:.0f} and {BUDGETS['quick']:.0f} false alarms. The fixed rule is "
            "the one this project started with. Intervals are 95%, resampling whole days."
        ),
        "",
        (
            f"**What the model buys is time.** One signal alone catches almost as many pumps: "
            f"{one['careful']['caught_of_moved']:.0%} at "
            f"{one['careful']['false_per_100_days']:.1f} false alarms, with an interval that "
            f"overlaps the one of the model, and at the loose budget there is no difference at all. "
            f"But it needs a median of {one['careful']['median_seconds']:.0f} seconds, against "
            f"{careful['median_seconds']:.0f}, and it knows {one['careful']['caught_in_5s']:.0%} of "
            f"the pumps within five seconds, against {careful['caught_in_5s']:.0%}. In a market where "
            "five seconds decide who loses, that is the difference."
        ),
        "",
        (
            f"**The dates matter.** On development the strict threshold caught "
            f"{dev['careful']['caught_of_moved']:.0%} at {dev['careful']['false_per_100_days']:.1f} "
            f"false alarms, and on the newest dates {careful['caught_of_moved']:.0%} at "
            f"{careful['false_per_100_days']:.1f}. Pumps changed between one period and the other, so "
            "the next one may move the numbers again."
        ),
        "",
        (
            f"How well each one ranks the same cases, {MAIN_MOMENT} seconds after the start, over the "
            f"{main['pumps']} pumps that opened a case:"
        ),
        "",
        *_table(["", "ROC-AUC", "PR-AUC"], ranking),
        (
            f"**ROC-AUC flatters every detector here.** One signal alone already ranks these cases "
            f"at {one['careful']['ranking']['roc_auc']:.3f}, so {main['roc_auc']:.3f} says little by "
            "itself. It was the headline that [the protocol](adr/0005-learned-detector.md) had fixed. "
            "After seeing this, the first page moved to the pumps caught and the false alarms, and "
            "that change was made after opening the test."
        ),
        "",
        (
            f"PR-AUC depends on how common pumps are. Here they are "
            f"{main['pumps'] / (main['pumps'] + main['ordinary']):.0%} of the cases, far more than "
            "in a real market. The next section has the real proportion."
        ),
        "",
        "### With the clock",
        "",
        (
            "Groups like to act on the hour, so a detector may also learn the time. It is kept apart "
            "because changing that habit costs a group nothing."
        ),
        "",
        *_table(IN_USE, timed),
        (
            f"**With the clock, the published signals are as good as these.** They catch "
            f"{theirs['caught_of_moved']:.0%} at {theirs['false_per_100_days']:.1f} false alarms, and "
            f"the model of this project {ours['caught_of_moved']:.0%} at "
            f"{ours['false_per_100_days']:.1f}. The signals added here help when the time says "
            "nothing, and at the strict budget they still give the alarm sooner."
        ),
        "",
    ]


def _said(r: dict) -> str:
    return SAID.get(r["signal"], f"`{r['signal']}`")


def _market(result: dict) -> list[str]:
    months = result["second"]["months"]
    busy = months["busiest"]
    rows = []
    for budget, name in NAMES.items():
        for m in months.values():
            for who, label in (("model", f"Model, {name}"), ("alone", f"One signal, {name}")):
                r = m["detectors"][who][budget]
                rows.append(
                    [
                        m["month"],
                        f"**{label}**" if who == "model" else label,
                        f"{r['alarms']}",
                        f"{r['listed']} ({r['precision']:.0%}, {_span(*r['precision_95'])})",
                        f"{r['unlisted_per_100_coin_days']:.1f}",
                        f"{r['worked_caught']} of {m['worked']}",
                    ]
                )
    strict = {k: m["detectors"]["model"]["careful"] for k, m in months.items()}
    single = {k: m["detectors"]["alone"]["careful"] for k, m in months.items()}
    unlisted = {k: r["alarms"] - r["listed"] for k, r in strict.items()}
    on_time = sum(r["near_half_hour_unlisted"] for r in strict.values())
    expected = sum(months[k]["among_all"]["near_half_hour"] * n for k, n in unlisted.items())
    shaped = sum(a["pump_shaped"] for r in strict.values() for a in r["each"])
    alarms, listed = (sum(r[k] for r in strict.values()) for k in ("alarms", "listed"))
    fewer = sum(r["alarms"] for r in single.values())
    usual = np.mean([m["among_all"]["pump_shaped"] for m in months.values()])
    return [
        "## Three whole months of the whole market",
        "",
        (
            "The sample above is chosen, so it cannot say how many alarms would be true. This can: "
            "every pair against bitcoin on Binance, every day of the month, with nothing left out. "
            "The model and the thresholds are the same. The months were chosen by the lists, never by "
            f"the detector: {busy['month']} ties for the most successful pumps, "
            f"{months['ordinary']['month']} has the median number and {months['quiet']['month']} the "
            "fewest."
        ),
        "",
        *_table(
            ["Month", "Coins", "Days of one coin", "Sharp rises", "Successful pumps on the lists"],
            [
                [
                    m["month"],
                    f"{m['coins']}",
                    f"{m['coin_days']:,}",
                    f"{m['rises']:,}",
                    f"{m['worked']}",
                ]
                for m in months.values()
            ],
        ),
        *_table(
            [
                "Month",
                "Threshold",
                "Alarms",
                "On either list",
                "Unlisted, per 100 coin-days",
                "Successful pumps caught",
            ],
            rows,
        ),
        (
            f"**Few alarms can be confirmed.** At the strict threshold {listed} of {alarms} match a "
            f"known announcement: {strict['busiest']['precision']:.0%} in the busiest month, "
            f"{strict['ordinary']['precision']:.0%} in the ordinary one and "
            f"{strict['quiet']['precision']:.0%} in the quiet one. Two things pull in opposite "
            "directions: no list is complete, which hides true alarms, and a month with more pumps "
            "always looks better, whatever the detector."
        ),
        "",
        (
            f"**Over whole months, one signal alone asks for less attention.** At the strict budget it "
            f"raises {fewer} alarms against {alarms}, with "
            f"{sum(r['listed'] for r in single.values())} on a list against {listed}. The model "
            "answers sooner and pays for it with more alarms."
        ),
        "",
        (
            f"**The clock says the lists miss some.** Groups act on the hour or the half hour. Of "
            f"the {sum(unlisted.values())} strict alarms of the model on neither list, {on_time} "
            f"opened within two minutes of one. At the rate of all the sharp rises of each month, "
            f"{expected:.0f} would be expected. The model never sees the clock. Some of them are "
            "probably pumps nobody recorded, but this cannot prove which, so all of them count as "
            "wrong."
        ),
        "",
        (
            "**The shape says nothing.** The plan was to use it as a second hint: a peak within five "
            "minutes, and half of the climb given back half an hour later. "
            f"{shaped / alarms:.0%} of the strict alarms have it, and so do {usual:.0%} of all sharp "
            "rises. In these markets most rises end like that, with a group behind them or without "
            "one."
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
    exits = result["second"]["exits"]
    everybody = {w["way"]: w for w in exits["everybody"]}
    mine = {w["way"]: w for w in exits["careful"]}
    careful, wait = mine["detector, careful"], mine["30 seconds"]
    total, out = everybody["detector, careful"], everybody["detector, careful"]["never_bought"]
    quick = exits["quick"][0]

    def rows(ways: list[dict]) -> list[list[str]]:
        return [
            [
                w["way"].replace("careful", "strict").replace("quick", "loose").capitalize(),
                f"{w['median']:.2f}",
                f"{w['mean']:.2f}",
                f"{w['losing']:.0%}",
                f"{w['worst_tenth']:.2f}",
            ]
            for w in ways
        ]

    head = ["Sell after", "Median", "Mean", "Lost money", "Worst tenth"]
    waits = [w for w in exits["everybody"] if not w["way"].startswith("detector")]
    return [
        "## Is the alarm good advice?",
        "",
        (
            f"In each of the {total['pumps']} pumps that opened a case somebody buys {BUY_AFTER} "
            "seconds after the start, and every sale takes one second. The result is what $1 became, "
            "without fees."
        ),
        "",
        (
            f"**Most of the time the advice is not to buy.** The strict alarm rings before the "
            f"purchase in {out} of the {total['pumps']}, and the loose one in "
            f"{everybody['detector, quick']['never_bought']}. Whoever bought all of them anyway got "
            "this:"
        ),
        "",
        *_table(head, rows(waits)),
        f"In the {careful['pumps']} pumps in which the strict alarm had not rung yet:",
        "",
        *_table(head, rows(exits["careful"])),
        (
            f"**For whoever did buy, it avoids losses and gives up gains.** Selling at the alarm loses "
            f"money in {careful['losing']:.0%} of them, against {wait['losing']:.0%} for selling at 30 "
            f"seconds, and earns {careful['mean']:.2f} on average against {wait['mean']:.2f}, because "
            f"it leaves while the price is still climbing. With the loose threshold there are only "
            f"{quick['pumps']} buyers, too few to say much: {quick['losing']:.0%} lose."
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
            "moved before its minute began. So this table counts from the move itself: the clock "
            "starts at the end of the first second in which the price was 3% above normal, the first "
            "instant in which anybody could know it. The result is what $1 became fifteen minutes "
            "later."
        ),
        "",
        *_table(["Bought after", "Median", "Lost money"], rows),
        (
            "**Most of the damage is done before anybody can see it.** Until the third measurement "
            "this table started the clock at the beginning of that second, which nobody can know "
            "until it ends, and its first row said 35%. `wys late` prints the same table counted from "
            'the announced minute. There the losses look smaller, because a purchase "at 5 seconds" '
            "is sometimes made before the move."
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
    dev = result["development"]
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
    ]


def _others(result: dict) -> list[str]:
    rows = [
        [r["split"], f"{r['pumps']}", *(f"{r[k]:.3f}" for k in ("precision", "recall", "f1"))]
        + [f"{r['roc_auc']:.4f}"]
        for r in result["published"]
    ]
    strict = {
        m["month"]: m["detectors"]["model"]["careful"]["unlisted_per_100_coin_days"]
        for m in result["second"]["months"].values()
    }
    return [
        "## Against published work",
        "",
        (
            "- [Kamps and Kleinberg (2018)](https://doi.org/10.1186/s40163-018-0093-5) were the first: "
            "hourly candles, and thresholds on price and volume, with no confirmed pumps to check "
            "against."
        ),
        (
            "- [Xu and Livshits (2019)](https://www.usenix.org/conference/usenixsecurity19/"
            "presentation/xu-jiahua) predict which coin will be pumped, before it happens. That is "
            "another question."
        ),
        (
            "- [La Morgia et al. (2023)](https://doi.org/10.1145/3561300) detect the pump in 25 "
            "seconds with signals about rush orders, and publish their list and their features. This "
            "project starts from there."
        ),
        "",
        (
            "La Morgia et al. classify every 25-second slice of the days around a pump. Their method, "
            "run here on their data:"
        ),
        "",
        *_table(["Split", "Pumps", "Precision", "Recall", "F1", "ROC-AUC"], rows),
        (
            f"The paper reports an F1 of {PAPER_F1:.3f} with five folds, and this rerun stays "
            f"{PAPER_F1 - result['published'][0]['f1']:.3f} below. The features and the settings of "
            "the forest are theirs; the folds and the library version may not be. Their ROC-AUC is "
            "almost 1 because nearly every slice is quiet, so it is not comparable with this report."
        ),
        "",
        (
            "**False alarms can be compared.** They also left their detector running over the whole "
            "history of three coins (table 5 of the paper):"
        ),
        "",
        *_table(
            ["Whose", "Where", "Days of one coin", "Alarms", "Per 100 days"],
            [
                *(
                    [
                        "La Morgia et al., every alarm",
                        coin,
                        f"{days:,}",
                        f"{n}",
                        f"{100 * n / days:.1f}",
                    ]
                    for coin, days, n in PAPER_LONG
                ),
                *(
                    [
                        "This model, strict, alarms on neither list",
                        f"All pairs, {m['month']}",
                        f"{m['coin_days']:,}",
                        f"{r['alarms'] - r['listed']}",
                        f"{strict[m['month']]:.1f}",
                    ]
                    for m in result["second"]["months"].values()
                    for r in (m["detectors"]["model"]["careful"],)
                ),
            ],
        ),
        (
            "They are of the same size. The rows are not a contest: coins, years and what counts as "
            "an alarm are different."
        ),
        "",
        (
            'The direct comparison is in the first tables, as "Published signals": their kind of '
            "signals and their forest, described at the same nine moments as this model, trained "
            "walk-forward on the same development dates and given thresholds for the same budgets. "
            "What is new here is that every case is a sharp rise, the split by date with a week in "
            "between, and whole months of a whole market with every alarm published."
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
            "[EVALUATION-ADDENDUM.md](EVALUATION-ADDENDUM.md) and "
            "[its sequel](EVALUATION-ADDENDUM-2.md) say which questions, what was already known, and "
            "were committed before running the rest."
        ),
        (
            "- An ordinary day is one without a known announcement within a week. Some are probably "
            "pumps nobody listed. See [ERRORS.md](ERRORS.md)."
        ),
        (
            "- Ardia and Bluteau call an announcement successful when volume jumps. That favours "
            "detectors that watch volume, and the single signals most of all."
        ),
        "- One exchange, pairs against bitcoin, 2018 to 2022.",
        "- Trades are historical files. Live, the delay of the connection would be added.",
        "",
    ]
