"""Picks the rounds people play, by rule, and asks the detector about each one.

Nobody chooses a coin by hand. The pumps come from the quarter that moved most, spread evenly from
the worst to the best result for a late buyer, plus the wildest of all. The ordinary rounds are the
strongest rises of the days without an announcement, so that size does not give the answer away.
"""

from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import polars as pl

from wys.alarms import Playable, alarm_times
from wys.bars import make_bars
from wys.learn import STEPS
from wys.rounds import BUY_DELAY, STEP_MS, looks_scheduled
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
        price = make_bars(trades, bought, until, STEP_MS).price
        if np.isnan(price[0]) or trades.ms[-1] < bought + 900_000:
            return None
        path = price / price[0]
        return {
            **case,
            "trades": int(((trades.ms >= bought) & (trades.ms < until)).sum()),
            "peak": float(path.max()),
            "low": float(path.min()),
            "end": float(path[-1]),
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


def pick(found: pl.DataFrame) -> tuple[list[dict], dict]:
    """The rounds in playing order, and the second wildest pump, which opens the page."""
    pumps = found.filter(pl.col("pump") & (pl.col("gain") >= MOVED)).with_columns(
        swing=pl.col("peak") / pl.col("low")
    )
    wild = pumps.sort("peak", "id", descending=True).head(2).to_dicts()
    border = pumps["swing"].quantile(0.75, "linear")
    moved = pumps.filter(
        (pl.col("swing") >= border) & ~pl.col("id").is_in([w["id"] for w in wild])
    ).sort("end", "id")
    count = 3 * SESSIONS - 1
    spread = [moved.row(int((i + 0.5) / count * moved.height), named=True) for i in range(count)]

    calm = found.filter(~pl.col("pump"))
    apart = pl.Series([not looks_scheduled(ms) for ms in calm["opened_ms"]], dtype=pl.Boolean)
    ordinary = (
        calm.filter(apart)
        .sort("peak", "id", descending=True)
        .unique("symbol", keep="first", maintain_order=True)
        .head(2 * SESSIONS)
        .to_dicts()
    )
    return in_order([*spread, wild[0]], ordinary), wild[1]


def in_order(pumps: list[dict], ordinary: list[dict]) -> list[dict]:
    """Every session mixes a bad, a middling and a good pump with two ordinary rises.

    The first one opens with a loss and closes with the wildest. The others are shuffled, so the
    place of a round says nothing about what it is.
    """
    bad, middling, good = (pumps[k * SESSIONS : (k + 1) * SESSIONS] for k in range(3))
    good = [good[-1], *good[:-1]]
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
    alarms = alarm_times(playable, rows, threshold, data)

    def told(r: dict) -> dict:
        return {
            "coin": r["symbol"],
            "openedAt": r["opened_ms"],
            "announcedAt": announced[r["symbol"], r["day"].isoformat()] if r["pump"] else None,
            "alarmAt": alarms[r["id"]],
        }

    return {
        "threshold": threshold,
        "opening": told(opening),
        "rounds": [told(r) for r in rounds],
    }
