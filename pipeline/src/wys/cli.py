"""wys build: reads candidates.toml, downloads what is missing and writes rounds.json.
wys late: measures every announced pump for buyers of different speed.
wys evaluate: compares detectors on development dates. With --open-test it also scores the newest
dates and writes docs/EVALUATION.md.
wys alarms: asks the learned detector about each round and writes pipeline/alarms.json.
The last two need the `model` dependency group.
"""

import argparse
import json
import sys
import tomllib
from collections import Counter
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import jsonschema
import numpy as np

from wys.events import DATASET_URL, Event, parse_events
from wys.late import HORIZONS, late_buyers, path_after
from wys.rounds import (
    DELAY_STEPS,
    STEP_MS,
    Kind,
    Round,
    build_round,
    looks_scheduled,
    steepest_minute,
)
from wys.trades import BASE, MissingDay, Trades, load_event_list, load_trades

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "pipeline" / "data"
ALARMS = ROOT / "pipeline" / "alarms.json"
SEVEN_DAYS_MS = 7 * 24 * 3600 * 1000


def main() -> int:
    parser = argparse.ArgumentParser(prog="wys", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("build")
    build.add_argument("--out", type=Path, default=ROOT / "web" / "public" / "rounds.json")
    commands.add_parser("late")
    evaluate = commands.add_parser("evaluate")
    evaluate.add_argument("--open-test", action="store_true")
    commands.add_parser("alarms")
    args = parser.parse_args()

    config = tomllib.loads((ROOT / "pipeline" / "candidates.toml").read_text("utf-8"))
    if args.command == "evaluate":
        from wys.evaluate import run  # heavy libraries, only needed here

        return run(config, ROOT, args.open_test)
    source = DATASET_URL.format(ref=config["dataset_commit"])
    text = load_event_list(source, config["dataset_sha256"], DATA / "pump_telegram.csv")
    events = parse_events(text)
    if args.command == "late":
        return _late(events)
    if args.command == "alarms":
        return _alarms(events, config)
    return _build(events, config, args.out)


def _build(events: list[Event], config: dict, out: Path) -> int:
    known = json.loads(ALARMS.read_text("utf-8"))
    rounds = _rounds(events, config, lambda r: known["alarms"][r.id])

    document = to_document(rounds, config["dataset_commit"])
    out.parent.mkdir(parents=True, exist_ok=True)
    part = out.with_suffix(".part")
    part.write_text(json.dumps(document, separators=(",", ":")), "utf-8")
    part.replace(out)
    _report(rounds, out)
    return 0


def _alarms(events: list[Event], config: dict) -> int:
    from wys.alarms import Playable, alarm_times  # heavy libraries, only needed here
    from wys.study import coin_days, tables

    evaluation = json.loads((ROOT / "docs" / "evaluation.json").read_text("utf-8"))
    threshold = evaluation["newest"]["in_use"]["quick"]["threshold"]
    rows, _ = tables(coin_days(config, DATA), DATA)
    playable = [
        Playable(r.id, r.coin, r.bought_ms, r.until_ms)
        for r in _rounds(events, config, lambda _: None)
    ]
    found = alarm_times(playable, rows, threshold, DATA)
    document = {"threshold": threshold, "alarms": found}
    ALARMS.write_text(json.dumps(document, indent=1) + "\n", "utf-8", newline="\n")
    print(f"{sum(a is not None for a in found.values())} alarms in {len(found)} rounds")
    return 0


def _rounds(events: list[Event], config: dict, alarm: Callable[[Round], int | None]) -> list[Round]:
    with ThreadPoolExecutor(4) as pool:
        pumps = pool.map(lambda e: _pump(e, alarm), _find(events, config["pumps"]))
        ordinary = pool.map(lambda c: _ordinary(c, events, alarm), config["ordinary"])
        return sorted([*pumps, *ordinary], key=lambda r: r.moment_ms)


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


def to_document(rounds: list[Round], dataset_commit: str) -> dict:
    document = {
        "version": 1,
        "stepMs": STEP_MS,
        "delaySteps": DELAY_STEPS,
        "sources": {"events": DATASET_URL.format(ref=dataset_commit), "trades": BASE},
        "rounds": [r.as_json() for r in rounds],
    }
    jsonschema.validate(document, load_schema())
    return document


def load_schema() -> dict:
    return json.loads((ROOT / "contracts" / "rounds.schema.json").read_text("utf-8"))


def _find(events: list[Event], ids: list[str]) -> list[Event]:
    known = {e.id: e for e in events}
    return [known[i] for i in ids]


def _pump(event: Event, alarm: Callable[[Round], int | None]) -> Round:
    trades = load_trades(f"{event.symbol}BTC", event.day, DATA / "raw")
    return _with_alarm("pump", event.symbol, event.announced_ms, trades, alarm)


def _with_alarm(
    kind: Kind, coin: str, moment: int, trades: Trades, alarm: Callable[[Round], int | None]
) -> Round:
    silent = build_round(kind, coin, moment, trades, None)
    return build_round(kind, coin, moment, trades, alarm(silent))


def _ordinary(candidate: str, events: list[Event], alarm: Callable[[Round], int | None]) -> Round:
    coin, day = candidate.split(" ")
    trades = load_trades(f"{coin}BTC", day, DATA / "raw")
    moment = steepest_minute(trades)
    near = [e for e in events if e.symbol == coin and abs(e.announced_ms - moment) < SEVEN_DAYS_MS]
    if near:
        raise ValueError(f"{candidate} is within seven days of {near[0].id}")
    if looks_scheduled(moment):
        raise ValueError(f"{candidate} starts near a round hour, so it may be an unlisted pump")
    return _with_alarm("ordinary", coin, moment, trades, alarm)


def _report(rounds: list[Round], out: Path) -> None:
    print(f"{'round':<24}{'kind':<10}{'peak':>6}{'at':>8}{'held':>7}  detector")
    for r in rounds:
        if r.skipped:
            did = "stayed out"
        elif r.alert_index is None:
            did = f"saw nothing, x{r.detector_result:.2f}"
        else:
            did = f"sold at {r.alert_index * STEP_MS / 1000:.0f}s, x{r.detector_result:.2f}"
        peak = int(r.price.argmax())
        print(
            f"{r.id:<24}{r.kind:<10}{r.price[peak]:>6.2f}{peak * STEP_MS / 1000:>7.1f}s"
            f"{r.price[-1]:>7.2f}  {did}"
        )
    print(f"{len(rounds)} rounds, {out.stat().st_size // 1024} KB in {out}")


if __name__ == "__main__":
    sys.exit(main())
