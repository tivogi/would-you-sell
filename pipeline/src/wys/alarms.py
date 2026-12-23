"""When does the learned detector raise the alarm in each playable round?

Each round is judged by a model that had seen nothing from the week before it, nor anything later.
The answers go to alarms.json, so building the rounds needs neither the model nor its data.
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import numpy as np
import polars as pl

from wys.corpus import EMBARGO_DAYS, TEST_FROM, CoinDay
from wys.dataset import whole_flow
from wys.learn import CANDIDATES, matrix, pumps, signal_names
from wys.signals import SECOND, WATCH, Flow, describe, openings
from wys.study import CHOSEN
from wys.trades import load_trades


@dataclass(frozen=True, slots=True)
class Playable:
    id: str
    coin: str
    bought_ms: int
    until_ms: int

    @property
    def day(self) -> date:
        return datetime.fromtimestamp(self.bought_ms / 1000, UTC).date()


def known_by(day: date) -> date:
    """Last date the model may learn from. After the test begins, the tested model is used."""
    return min(day, TEST_FROM) - timedelta(days=EMBARGO_DAYS)


def alarm_times(
    rounds: list[Playable], rows: pl.DataFrame, threshold: float, data: Path
) -> dict[str, int | None]:
    names = signal_names(rows)
    out = {}
    for r in rounds:
        past = rows.filter(pl.col("day") < known_by(r.day))
        model = CANDIDATES[CHOSEN]().fit(matrix(past, names), pumps(past))

        def chance(cases: pl.DataFrame, model=model) -> np.ndarray:
            return model.predict_proba(matrix(cases, names))[:, 1]

        flow, start_ms = whole_flow(
            CoinDay(r.coin, r.day, None, ""), lambda p, d: load_trades(p, d, data / "raw")
        )
        first, last = ((ms - start_ms) // SECOND for ms in (r.bought_ms, r.until_ms))
        second = first_alarm(flow, chance, threshold, first - WATCH, last)
        out[r.id] = None if second is None else start_ms + second * SECOND
    return out


def first_alarm(
    flow: Flow,
    chance: Callable[[pl.DataFrame], np.ndarray],
    threshold: float,
    start: int,
    stop: int,
) -> int | None:
    """First second, from `start` to `stop`, in which the alarm is known."""
    for opening in openings(flow):
        if not start - WATCH <= opening < stop:
            continue
        watched = range(int(opening), min(int(opening) + WATCH, stop))
        cases = pl.DataFrame([describe(flow, int(opening), s) for s in watched])
        rang = np.flatnonzero(chance(cases) >= threshold)
        # A second is only known once it is over, hence the + 1.
        known = [watched[i] + 1 for i in rang if watched[i] + 1 >= start]
        if known:
            return known[0]
    return None
