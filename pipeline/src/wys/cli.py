"""wys build: turns chosen.json into web/public/rounds.json, downloading what is missing.
wys late: measures every announced pump for buyers of different speed.
wys evaluate: compares detectors on development dates. With --open-test it also scores the newest
dates and writes docs/EVALUATION.md.
wys choose: picks the rounds by rule, asks the detector about each and writes chosen.json.
The last two need the `model` dependency group.
"""

import argparse
import json
import re
import sys
import tomllib
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path

import jsonschema
import numpy as np

from wys.corpus import ARDIA_URL
from wys.events import DATASET_URL, Event, parse_events
from wys.late import HORIZONS, late_buyers, path_after
from wys.rounds import BUY_DELAY, DELAY_STEPS, LATER, STEP_MS, Round, build_round
from wys.trades import BASE, MissingDay, join, load_event_list, load_trades

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "pipeline" / "data"
CHOSEN = ROOT / "pipeline" / "chosen.json"
EVALUATION = ROOT / "docs" / "evaluation.json"


def main() -> int:
    parser = argparse.ArgumentParser(prog="wys", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("build")
    build.add_argument("--out", type=Path, default=ROOT / "web" / "public" / "rounds.json")
    commands.add_parser("late")
    evaluate = commands.add_parser("evaluate")
    evaluate.add_argument("--open-test", action="store_true")
    commands.add_parser("choose")
    args = parser.parse_args()

    config = tomllib.loads((ROOT / "pipeline" / "sources.toml").read_text("utf-8"))
    if args.command == "evaluate":
        from wys.evaluate import run  # heavy libraries, only needed here

        return run(config, ROOT, args.open_test)
    source = DATASET_URL.format(ref=config["dataset_commit"])
    text = load_event_list(source, config["dataset_sha256"], DATA / "pump_telegram.csv")
    events = parse_events(text)
    if args.command == "late":
        return _late(events)
    if args.command == "choose":
        return _choose(config)
    return _build(config, args.out)


def _build(config: dict, out: Path) -> int:
    chosen = json.loads(CHOSEN.read_text("utf-8"))
    with ThreadPoolExecutor(4) as pool:
        opening, *rounds = pool.map(_round, [chosen["opening"], *chosen["rounds"]])
    evaluation = json.loads(EVALUATION.read_text("utf-8"))
    document = to_document(rounds, opening, facts(evaluation), config)
    out.parent.mkdir(parents=True, exist_ok=True)
    part = out.with_suffix(".part")
    part.write_text(json.dumps(document, separators=(",", ":")), "utf-8")
    part.replace(out)
    _report([*rounds, opening], out)
    return 0


def _round(chosen: dict) -> Round:
    coin, opened = chosen["coin"], chosen["openedAt"]
    today = datetime.fromtimestamp(opened / 1000, UTC).date()
    days = (today - timedelta(days=1), today)
    trades = join([load_trades(f"{coin}BTC", d.isoformat(), DATA / "raw") for d in days])
    return build_round(
        coin,
        opened,
        trades,
        announced_ms=chosen["announcedAt"],
        alarm_ms=chosen["alarmAt"],
        watched=[(w["from"], w["scores"]) for w in chosen["watched"]],
        times_usual=chosen["timesUsual"],
    )


def _choose(config: dict) -> int:
    from wys.choose import choose  # heavy libraries, only needed here
    from wys.study import coin_days, tables

    evaluation = json.loads(EVALUATION.read_text("utf-8"))
    days = coin_days(config, DATA)
    rows, studied = tables(days, DATA)
    announced = {(d.symbol, d.day.isoformat()): d.pump_ms for d in days if d.pump_ms is not None}
    threshold = evaluation["newest"]["in_use"]["quick"]["threshold"]
    found = choose(rows, studied, announced, threshold, DATA)
    CHOSEN.write_text(to_text(found), "utf-8", newline="\n")
    alarms = sum(r["alarmAt"] is not None for r in found["rounds"])
    print(f"{len(found['rounds'])} rounds, the detector raised the alarm in {alarms}")
    return 0


def to_text(found: dict) -> str:
    """One line per field, and one for every list of scores."""
    text = json.dumps(found, indent=1)
    return re.sub(r"\[[\d.,\s]+\]", lambda m: " ".join(m[0].split()), text) + "\n"


def _late(events: list[Event]) -> int:
    with ThreadPoolExecutor(6) as pool:
        found = list(pool.map(_path, events))
    paths = np.array([p for p in found if isinstance(p, np.ndarray)])
    reasons = Counter(p for p in found if isinstance(p, str))
    print(f"{len(events)} announced pumps, {len(paths)} measured, left out: {dict(reasons)}")
    print("Median result of $1, and share of cases that lose money\n")
    print("order sent   " + "".join(f"{h // 60} min later".rjust(16) for h in HORIZONS))
    rows = late_buyers(paths)
    for i in range(0, len(rows), len(HORIZONS)):
        line = rows[i : i + len(HORIZONS)]
        cells = "".join(f"{r['median']:.2f}  {r['losing']:>4.0%}".rjust(16) for r in line)
        print(f"after {line[0]['delay']:>2} s   {cells}")
    return 0


def _path(event: Event) -> np.ndarray | str:
    try:
        path = path_after(
            event.announced_ms, load_trades(f"{event.symbol}BTC", event.day, DATA / "raw")
        )
    except MissingDay:
        return "no trades published"
    return "no trades before the announcement" if path is None else path


def facts(evaluation: dict) -> dict:
    """The measured numbers that the game tells people, so that none is typed in the page."""
    late = evaluation["second"]["seconds"]
    losing = {r["delay"]: r["losing"] for r in late["rows"] if r["horizon"] == LATER}
    use = evaluation["newest"]["in_use"]["quick"]
    return {
        "late": {
            "pumps": late["pumps"],
            "losing": losing[BUY_DELAY],
            "losingAtOnce": losing[0],
        },
        "detector": {
            "caught": use["caught_of_moved"],
            "falsePer100Days": use["false_per_100_days"],
            "wait": use["median_seconds"],
            "threshold": use["threshold"],
        },
    }


def to_document(rounds: list[Round], opening: Round, measured: dict, config: dict) -> dict:
    document = {
        "version": 5,
        "stepMs": STEP_MS,
        "delaySteps": DELAY_STEPS,
        "waitSteps": BUY_DELAY * 1000 // STEP_MS,
        "sources": {
            "events": DATASET_URL.format(ref=config["dataset_commit"]),
            "moreEvents": ARDIA_URL.format(ref=config["ardia"]["commit"]),
            "trades": BASE,
        },
        "facts": measured,
        "opening": opening.as_json(),
        "rounds": [r.as_json() for r in rounds],
    }
    jsonschema.validate(document, load_schema())
    return document


def load_schema() -> dict:
    return json.loads((ROOT / "contracts" / "rounds.schema.json").read_text("utf-8"))


def _report(rounds: list[Round], out: Path) -> None:
    print(f"{'round':<24}{'kind':<10}{'peak':>6}{'at':>8}{'2 min':>7}{'15 min':>7}  detector")
    for r in rounds:
        if r.skipped:
            did = f"warned {-r.alert_index * STEP_MS / 1000:.0f}s before, stayed out"
        elif r.alert_index is None:
            did = f"never sold, x{r.detector_result:.2f}"
        else:
            did = f"sold at {r.alert_index * STEP_MS / 1000:.0f}s, x{r.detector_result:.2f}"
        peak = int(r.price.argmax())
        kind = "ordinary" if r.announced_ms is None else "pump"
        print(
            f"{r.id:<24}{kind:<10}{r.price[peak]:>6.2f}{peak * STEP_MS / 1000:>7.1f}s"
            f"{r.price[-1]:>7.2f}{r.later:>7.2f}  {did}"
        )
    for i in range(0, len(rounds) - 1, 5):
        five = rounds[i : i + 5]
        waited, detector = (
            100 * sum(v) for v in ([r.later for r in five], [r.detector_result for r in five])
        )
        print(
            f"game {i // 5 + 1}: never selling ${waited:.0f}, the detector ${detector:.0f}, of $500"
        )
    print(f"{len(rounds)} rounds, {out.stat().st_size // 1024} KB in {out}")


if __name__ == "__main__":
    sys.exit(main())
