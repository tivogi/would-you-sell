"""The rule that picks the rounds."""

from datetime import date

import numpy as np
import polars as pl

from wys.choose import SESSIONS, pick

NOON = 1_600_000_860_000  # a quarter past, far from any half hour


def cases(count: int = 200) -> pl.DataFrame:
    rng = np.random.default_rng(4)
    pump = np.arange(count) % 2 == 0
    peak = 1 + rng.exponential(0.3, count)
    low = 1 - rng.uniform(0, 0.4, count)
    return pl.DataFrame(
        {
            "id": [f"C{i:03}" for i in range(count)],
            "symbol": [f"C{i % 90}" for i in range(count)],
            "day": [date(2020, 1, 1)] * count,
            "opened_ms": [NOON] * count,
            "pump": pump,
            "gain": [0.3 if p else None for p in pump],
            "peak": peak,
            "low": low,
            "climb": 1 + rng.exponential(0.05, count),
            "later": low + rng.random(count) * (peak - low),
        }
    )


def test_every_game_mixes_scams_and_ordinary_rises():
    rounds, opening = pick(cases())
    assert len(rounds) == 5 * SESSIONS == len({r["id"] for r in rounds})
    assert opening["id"] not in {r["id"] for r in rounds}
    middle = np.median([r["later"] for r in rounds if r["pump"]])
    for s in range(SESSIONS):
        five = rounds[5 * s : 5 * s + 5]
        assert sum(r["pump"] for r in five) == 3
        assert min(r["later"] for r in five if r["pump"]) < middle


def test_the_first_game_opens_with_a_loss_and_closes_with_the_wildest():
    found = cases()
    rounds, title = pick(found)
    peaks = found.filter("pump")["peak"].sort(descending=True)
    assert title["peak"] == peaks[0] and rounds[4]["peak"] == peaks[1]
    bad = sorted((r for r in rounds if r["pump"] and r is not rounds[4]), key=lambda r: r["later"])
    assert rounds[0] in bad[:SESSIONS]
    assert rounds[0]["peak"] == max(r["peak"] for r in bad[:SESSIONS])


def test_ordinary_rises_are_not_chosen_for_going_up_later():
    """Turning every ordinary rise into a fall of the same swing changes none of the choices."""
    found = cases()
    ordinary = ~pl.col("pump")
    swing = pl.col("peak") / pl.col("low")
    fallen = found.with_columns(
        peak=pl.when(ordinary).then(1.0).otherwise("peak"),
        low=pl.when(ordinary).then(1 / swing).otherwise("low"),
        later=pl.when(ordinary).then(1 / swing).otherwise("later"),
    )
    before, after = ([r["id"] for r in pick(f)[0]] for f in (found, fallen))
    assert before == after


def test_a_rise_near_a_round_hour_is_never_called_ordinary():
    found = cases().with_columns(
        opened_ms=pl.when(pl.col("id") == "C001").then(1_600_002_000_000).otherwise("opened_ms"),
        peak=pl.when(pl.col("id") == "C001").then(9.0).otherwise("peak"),
        climb=pl.when(pl.col("id") == "C001").then(9.0).otherwise("climb"),
    )
    assert "C001" not in {r["id"] for r in pick(found)[0]}


def test_the_choice_is_always_the_same():
    assert pick(cases()) == pick(cases().sample(fraction=1, shuffle=True, seed=1))
