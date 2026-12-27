"""The detector inside the game: same promise, no future."""

from dataclasses import fields
from datetime import date

import numpy as np
import pytest
from market import market

from wys.alarms import alarm, answer, first_alarm, known_by, looks
from wys.corpus import TEST_FROM
from wys.signals import DAY, Flow, make_flow, openings

PUMP = DAY + 50_000


@pytest.fixture(scope="module")
def flow() -> Flow:
    return make_flow(market(pump_at=PUMP), 0, 2 * DAY)


def slow(cases):
    """A stand-in for the model: sure of itself from the fourth second on."""
    return np.where(cases["elapsed"] >= 3, 0.9, 0.1)


def test_an_alarm_is_known_when_its_second_is_over(flow):
    opening = int(openings(flow)[0])
    assert first_alarm(flow, slow, 0.5, PUMP - 60, PUMP + 120) == opening + 4
    assert first_alarm(flow, slow, 0.95, PUMP - 60, PUMP + 120) is None


def test_alarms_before_the_watch_or_after_the_round_do_not_count(flow):
    opening = int(openings(flow)[0])
    assert first_alarm(flow, slow, 0.5, opening + 300, opening + 400) is None
    assert first_alarm(flow, slow, 0.5, opening - 200, opening - 100) is None


def test_the_alarm_does_not_depend_on_what_comes_next(flow):
    known = first_alarm(flow, slow, 0.5, PUMP - 60, PUMP + 120)
    cut = Flow(
        **{
            f.name: np.concatenate([getattr(flow, f.name)[:known], np.full(2 * DAY - known, 1e6)])
            for f in fields(flow)
        }
    )
    assert first_alarm(cut, slow, 0.5, PUMP - 60, PUMP + 120) == known


def test_every_second_of_the_watch_is_told_and_the_alarm_is_one_of_them(flow):
    opening = int(openings(flow)[0])
    seen = looks(flow, slow, opening - 60, opening + 120)
    told = answer(flow, seen, 0.5, opening - 60, start_ms=1000)
    first, scores = told.watched[0]
    assert (first, len(scores)) == (1000 + (opening + 1) * 1000, 60)
    assert scores[:5] == [0.1, 0.1, 0.1, 0.9, 0.9]
    assert told.alarm_ms == first + 3 * 1000
    assert alarm(seen, 0.95, opening - 60) is None


def test_what_was_traded_at_the_alarm_can_be_counted_by_hand(flow):
    opening = int(openings(flow)[0])
    seen = looks(flow, slow, opening - 60, opening + 120)
    told = answer(flow, seen, 0.5, opening - 60, 0).times_usual
    last = slice(opening - 1, opening + 4)  # the five seconds that end with the alarm
    usual = flow.value[opening - DAY : opening - 60].mean() * 5
    assert told == pytest.approx(flow.value[last].sum() / usual, abs=0.05)
    assert answer(flow, seen, 0.95, opening - 60, 0).times_usual is None


def test_a_round_is_judged_by_a_model_from_before_it():
    assert known_by(date(2019, 8, 1)) == date(2019, 7, 25)
    assert known_by(date(2021, 1, 9)) < TEST_FROM
