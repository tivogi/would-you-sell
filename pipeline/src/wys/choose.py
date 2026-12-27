"""Picks the rounds people play, by rule, and asks the detector about each one.

Nobody chooses a coin by hand. Both kinds come from the quarter of their kind that moved most, up or
down. The pumps are spread evenly from the worst to the best result for somebody who never sells. The
ordinary rises are the strongest *at the moment of buying*: choosing them by how high they went
later would make patience look clever.
"""

from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import polars as pl

from wys.alarms import Playable, answers
from wys.bars import make_bars
from wys.learn import STEPS
from wys.rounds import BEFORE, BUY_DELAY, LATER, STEP_MS, looks_scheduled
from wys.rounds import STEPS as ROUND_STEPS
from wys.study import READERS
from wys.trades import load_trades

SESSIONS = 4
LIVELY = 300  # trades in the two minutes. Fewer than that and the price stands still
MOVED = 0.05


class _Look:
    """What a buyer five seconds late would see in each case."""

    def __init__(self, data: Path) -> None:
        self.raw = data / "raw"

    def __call__(self, case: dict) -> dict | None:
        trades = load_trades(f"{case['symbol']}BTC", case["day"].isoformat(), self.raw)
        bought = case["opened_ms"] + BUY_DELAY * 1000
        until = bought + ROUND_STEPS * STEP_MS
        later = bought + LATER * 1000
        start = case["opened_ms"] - BEFORE * 1000
        price = make_bars(trades, start, later + STEP_MS, STEP_MS).price
        if np.isnan(price[0]) or trades.ms[-1] < later:
            return None
        paid = (bought - start) // STEP_MS
        whole = price[paid:] / price[paid]
        path = whole[:ROUND_STEPS]
        return {
            **case,
            "trades": int(((trades.ms >= bought) & (trades.ms < until)).sum()),
            "climb": float(price[paid] / price[0]),
            "peak": float(path.max()),
            "low": float(path.min()),
            "later": float(whole[-1]),
        }


def candidates(rows: pl.DataFrame, studied: pl.DataFrame, data: Path) -> pl.DataFrame:
    cases = rows.filter((pl.col("elapsed") == 0) & (pl.col("day") >= STEPS[0])).select(
        "id", "symbol", "day", "opened_ms", "pump"
    )
    with ProcessPoolExecutor(READERS) as pool:
        seen = pool.map(_Look(data), cases.iter_rows(named=True), chunksize=32)
        found = pl.DataFrame([s for s in seen if s])
    gains = studied.select("symbol", "day", "gain")
    return found.join(gains, on=["symbol", "day"], how="left").filter(pl.col("trades") >= LIVELY)


def lively(cases: pl.DataFrame) -> pl.DataFrame:
    """The quarter with the widest swing, up or down."""
    swing = pl.col("peak") / pl.col("low")
    return cases.filter(swing >= swing.quantile(0.75, "linear"))


def pick(found: pl.DataFrame) -> tuple[list[dict], dict]:
    """The rounds in playing order, and the wildest pump, which plays behind the title."""
    pumps = found.filter(pl.col("pump") & (pl.col("gain") >= MOVED))
    title, wild = pumps.sort("peak", "id", descending=True).head(2).to_dicts()
    rest = lively(pumps).filter(~pl.col("id").is_in([title["id"], wild["id"]])).sort("later", "id")
    count = 3 * SESSIONS - 1
    spread = [rest.row(int((i + 0.5) / count * rest.height), named=True) for i in range(count)]

    calm = found.filter(~pl.col("pump"))
    apart = pl.Series([not looks_scheduled(ms) for ms in calm["opened_ms"]], dtype=pl.Boolean)
    ordinary = (
        lively(calm.filter(apart))
        .sort("climb", "id", descending=True)
        .unique("symbol", keep="first", maintain_order=True)
        .head(2 * SESSIONS)
        .to_dicts()
    )
    return in_order(spread, wild, ordinary), title


def in_order(pumps: list[dict], wild: dict, ordinary: list[dict]) -> list[dict]:
    """Every game mixes a bad, a middling and a good pump with two ordinary rises.

    `pumps` go from the worst to the best result. The first game opens with the bad one that climbs
    most after the purchase, so that there is something to decide, and closes with the wildest. The
    others are shuffled, so the place of a round says nothing about what it is.
    """
    bad, middling = pumps[:SESSIONS], pumps[SESSIONS : 2 * SESSIONS]
    good = [wild, *pumps[2 * SESSIONS :]]
    first = max(bad, key=lambda r: (r["peak"], r["id"]))
    bad = [first, *(r for r in bad if r is not first)]
    rng = np.random.default_rng(0)
    out = []
    for s in range(SESSIONS):
        a, b = ordinary[s], ordinary[-1 - s]
        five = [bad[s], a, middling[s], b, good[s]]
        out += five if s == 0 else [five[i] for i in rng.permutation(5)]
    return out


def choose(
    rows: pl.DataFrame,
    studied: pl.DataFrame,
    announced: dict[tuple[str, str], int],
    threshold: float,
    data: Path,
) -> dict:
    """`announced` gives the listed time of each pump by coin and day."""
    rounds, opening = pick(candidates(rows, studied, data))
    playable = [
        Playable(
            r["id"],
            r["symbol"],
            r["opened_ms"] + BUY_DELAY * 1000,
            r["opened_ms"] + BUY_DELAY * 1000 + ROUND_STEPS * STEP_MS,
        )
        for r in (*rounds, opening)
    ]
    found = answers(playable, rows, threshold, data)

    def told(r: dict) -> dict:
        return {
            "coin": r["symbol"],
            "openedAt": r["opened_ms"],
            "announcedAt": announced[r["symbol"], r["day"].isoformat()] if r["pump"] else None,
            "alarmAt": found[r["id"]].alarm_ms,
            "watched": [{"from": ms, "scores": s} for ms, s in found[r["id"]].watched],
            "timesUsual": found[r["id"]].times_usual,
        }

    return {
        "threshold": threshold,
        "opening": told(opening),
        "rounds": [told(r) for r in rounds],
    }
