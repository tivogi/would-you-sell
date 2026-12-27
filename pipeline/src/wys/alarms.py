"""What does the learned detector think of each playable round, second by second?

Each round is judged by a model that had seen nothing from the week before it, nor anything later.
The answers go to chosen.json, so building the rounds needs neither the model nor its data.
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
from wys.signals import DAY, SECOND, WATCH, Flow, describe, openings
from wys.study import CHOSEN
from wys.trades import load_trades

FEW = 5  # seconds of trades that are told to people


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


@dataclass(frozen=True, slots=True)
class Look:
    """What the detector thinks once a second is over."""

    known: int  # the first second in which this can be known
    score: float
    opening: int


@dataclass(frozen=True, slots=True)
class Answer:
    alarm_ms: int | None
    watched: list[tuple[int, list[float]]]  # when each stretch begins, and one score per second
    times_usual: float | None  # what was traded when the alarm rang


def answers(
    rounds: list[Playable], rows: pl.DataFrame, threshold: float, data: Path
) -> dict[str, Answer]:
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
        seen = looks(flow, chance, first - WATCH, last)
        out[r.id] = answer(flow, seen, threshold, first - WATCH, start_ms)
    return out


def answer(flow: Flow, seen: list[Look], threshold: float, start: int, start_ms: int) -> Answer:
    rang = alarm(seen, threshold, start)
    stretches: list[tuple[int, list[float]]] = []
    for look in seen:
        now = start_ms + look.known * SECOND
        if not stretches or stretches[-1][0] + len(stretches[-1][1]) * SECOND != now:
            stretches.append((now, []))
        stretches[-1][1].append(round(look.score, 3))
    return Answer(
        None if rang is None else start_ms + rang.known * SECOND,
        stretches,
        None if rang is None else times_usual(flow, rang),
    )


def times_usual(flow: Flow, look: Look) -> float:
    """One of the things the model measures, as a person would say it: the value of the last seconds."""
    usual = flow.value[look.opening - DAY : look.opening - 60].mean() * FEW
    return round(float(flow.value[look.known - FEW : look.known].sum() / max(usual, 1e-9)), 1)


def looks(
    flow: Flow, chance: Callable[[pl.DataFrame], np.ndarray], start: int, stop: int
) -> list[Look]:
    """Every second that the detector watches between `start` and `stop`."""
    out = []
    for opening in map(int, openings(flow)):
        if not start - WATCH <= opening < stop:
            continue
        watched = range(opening, min(opening + WATCH, stop))
        scores = chance(pl.DataFrame([describe(flow, opening, s) for s in watched]))
        # A second is only known once it is over, hence the + 1.
        out += [Look(s + 1, float(p), opening) for s, p in zip(watched, scores, strict=True)]
    return out


def alarm(seen: list[Look], threshold: float, start: int) -> Look | None:
    return next((k for k in seen if k.known >= start and k.score >= threshold), None)


def first_alarm(
    flow: Flow,
    chance: Callable[[pl.DataFrame], np.ndarray],
    threshold: float,
    start: int,
    stop: int,
) -> int | None:
    """First second, from `start` to `stop`, in which the alarm is known."""
    rang = alarm(looks(flow, chance, start, stop), threshold, start)
    return None if rang is None else rang.known
