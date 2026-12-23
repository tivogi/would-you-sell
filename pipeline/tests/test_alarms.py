"""The detector inside the game: same promise, no future."""

from dataclasses import fields
from datetime import date

import numpy as np
import pytest
from market import market

from wys.alarms import first_alarm, known_by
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


def test_a_round_is_judged_by_a_model_from_before_it():
    assert known_by(date(2019, 8, 1)) == date(2019, 7, 25)
    assert known_by(date(2021, 1, 9)) < TEST_FROM
