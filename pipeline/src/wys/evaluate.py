"""Runs the evaluation from start to end."""

import json
import subprocess
from pathlib import Path

import numpy as np

from wys import market, report, second
from wys.charts import small_multiples
from wys.corpus import TEST_FROM, CoinDay
from wys.dataset import whole_flow
from wys.events import DATASET_URL, parse_events
from wys.measure import in_use_interval
from wys.published import FEATURES_URL, compare
from wys.signals import SECOND
from wys.study import (
    CHOSEN,
    RULE,
    announced,
    coin_days,
    collect,
    develop,
    frozen,
    newest,
    placebo,
    split,
    summary,
    tables,
)
from wys.trades import load_event_list, load_pinned, load_trades


def run(config: dict, root: Path, open_test: bool) -> int:
    data = root / "pipeline" / "data"
    days = coin_days(config, data)
    print(f"{len(days)} coin-days chosen, files: {dict(collect(days, data))}")
    rows, studied = tables(days, data)
    (old_rows, new_rows), (old_days, new_days) = split(rows), split(studied)
    dev = develop(old_rows, old_days)
    before = report.developed(dev)
    print(f"\nDevelopment, {before['days'][0]} to {before['days'][1]}")
    for label, r in before["scores"].items():
        print(f"  {label:<28} ROC-AUC {r['roc_auc']:.3f}   PR-AUC {r['pr_auc']:.3f}")
    for budget, r in before["in_use"].items():
        print(
            f"  {budget}: threshold {r['threshold']:.3f}, catches {r['caught_of_moved']:.0%}, "
            f"{r['false_per_100_days']:.1f} false alarms per 100 coin-days"
        )
    if not open_test:
        print("\nThe newest dates stay closed. Use --open-test once everything is decided.")
        return 0

    scores = newest(dev, new_rows)
    after = report.final(dev, new_rows, new_days, scores, placebo(dev, new_rows, days, data))
    more = _second(config, dev, new_rows, new_days, scores, data)
    result = {
        "test_from": TEST_FROM.isoformat(),
        "coin_days": {"pumps": sum(d.pump_ms is not None for d in days), "all": len(days)},
        "development": before,
        "newest": after,
        "published": _published(config, data),
        "second": more,
    }
    wrong = report.mistakes(new_rows, new_days, scores[CHOSEN], dev.thresholds["quick"])
    panels = [_panel(m, data) for m in wrong.iter_rows(named=True)]
    trade = report.figure(new_rows, new_days, scores, after, more)
    report.write(root / "docs", result, _commit(root), trade, small_multiples(panels))
    main = after["scores"][CHOSEN]
    print(f"\nNewest dates: ROC-AUC {main['roc_auc']:.3f}, written to docs/EVALUATION.md")
    return 0


def _second(config, dev, rows, studied, scores, data: Path) -> dict:
    """The questions written in docs/EVALUATION-ADDENDUM.md."""
    worked, failures, known = announced(config, data)
    worked = [(d.symbol, d.pump_ms) for d in worked]
    first, last = studied["day"].min(), studied["day"].max()
    failures = [d for d in failures if first <= d.day <= last]
    collect(failures, data)
    predict = frozen(dev)
    days = market.month_of_everything(market.MONTH, data)
    cache = data / f"market-{market.MONTH:%Y-%m}.parquet"
    everything, count = market.rises(days, cache, data)
    text = load_event_list(
        DATASET_URL.format(ref=config["dataset_commit"]),
        config["dataset_sha256"],
        data / "pump_telegram.csv",
    )
    return {
        "intervals": {
            name: in_use_interval(rows, studied, scores[label], t)
            for name, label, t in (
                *((b, CHOSEN, t) for b, t in dev.thresholds.items()),
                ("rule", RULE, 1.0),
            )
        },
        "one_number": {
            **summary(rows, second.one_number(rows)),
            "in_use": second.one_number_in_use(dev, rows, studied),
        },
        "published_signals": second.published_score(dev, rows, data),
        "failed": second.failed(failures, predict, dev.thresholds, data),
        "market": market.replay(everything, count, predict, dev.thresholds, known, worked, data),
        "exits": second.exits(rows, scores[CHOSEN], dev.thresholds, data),
        "seconds": second.seconds_that_cost(parse_events(text), data),
    }


def _published(config: dict, data: Path) -> list[dict]:
    """Slow and always the same for the same file, so it is computed once."""
    done = data / f"published-{config['features_sha256'][:12]}.json"
    if not done.exists():
        url = FEATURES_URL.format(ref=config["dataset_commit"])
        body = load_pinned(url, config["features_sha256"], data / "features_25S.csv.gz")
        done.write_text(json.dumps(compare(body)), "utf-8")
    return json.loads(done.read_text("utf-8"))


def _panel(mistake: dict, data: Path) -> dict:
    """Price from two minutes before the opening to five minutes after it."""
    coin_day = CoinDay(mistake["symbol"], mistake["day"], None, "")
    flow, start_ms = whole_flow(coin_day, lambda p, d: load_trades(p, d, data / "raw"))
    opening = (mistake["opened_ms"] - start_ms) // SECOND
    price = flow.price[opening - 120 : opening + 300]
    moment = np.datetime64(mistake["opened_ms"], "ms").astype("datetime64[s]").item()
    return {
        "title": f"{mistake['symbol']}, {moment:%Y-%m-%d %H:%M:%S}",
        "note": f"{mistake['kind']}, peak {price.max() / price[0] - 1:+.0%}",
        "price": price,
        "at": 120,
    }


def _commit(root: Path) -> str:
    done = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    )
    return done.stdout.strip()
