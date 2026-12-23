"""Which days are studied, and that training never touches what comes later."""

from datetime import date, timedelta

import numpy as np

from wys.corpus import (
    CLEAR_DAYS,
    TEST_FROM,
    Announcement,
    failed_days,
    in_test,
    ordinary_days,
    parse_announcements,
    pump_days,
)
from wys.events import Event
from wys.learn import EMBARGO_DAYS, STEPS, walk_forward

HOUR = 3_600_000
DAY = 24 * HOUR
T0 = 1_570_000_000_000  # October 2019

LIST = """\ufeffDate,Channel,Currency,Exchange,success,pump_date
2019-10-05T17:00:20Z,Some group,NAV,Binance,1,2019-10-05T17:00:00Z
2019-10-06T10:00:00Z,Some group,VIB,Binance,0,
"""


def test_failed_announcements_are_known_but_are_not_pumps():
    found = parse_announcements(LIST)
    assert [a.pump_ms is None for a in found] == [False, True]
    assert [d.id for d in pump_days([], found)] == ["NAV-2019-10-05"]


def test_a_late_post_about_a_pump_that_worked_is_not_a_failure():
    pumps = pump_days([Event("NAV", T0)], [])
    posts = [
        Announcement("NAV", T0 + 60_000, None),
        Announcement("VIB", T0 + HOUR, None),
        Announcement("VIB", T0 + HOUR + 30_000, None),  # another group, the same call
        Announcement("VIB", T0 + 9 * HOUR, None),
    ]
    assert [(d.symbol, d.pump_ms - T0) for d in failed_days(pumps, posts)] == [
        ("VIB", HOUR),
        ("VIB", 9 * HOUR),
    ]


def test_the_same_pump_on_both_lists_counts_once():
    listed = [Event("NAV", T0)]
    again = [Announcement("NAV", T0, T0 + 60_000), Announcement("NAV", T0, T0 + 3 * HOUR)]
    assert [(d.source, d.pump_ms - T0) for d in pump_days(listed, again)] == [
        ("sapienza", 0),
        ("ardia", 3 * HOUR),
    ]


def test_ordinary_days_stay_away_from_every_announcement():
    pumps = pump_days([Event("NAV", T0), Event("NAV", T0 + 40 * DAY)], [])
    failed = ("NAV", T0 + 20 * DAY)
    found = ordinary_days(pumps, [failed], per_pump=8)
    assert len(found) == len({d.id for d in found}) == 16
    known = [d.day for d in pumps] + [pumps[0].day + timedelta(days=20)]
    assert min(abs((d.day - k).days) for d in found for k in known) > CLEAR_DAYS
    assert found == ordinary_days(pumps, [failed], per_pump=8)


def test_an_ordinary_day_is_on_the_same_side_of_the_split_as_its_pump():
    pump = pump_days([Event("NAV", 1_602_000_000_000)], [])  # a few days after the split
    assert all(in_test(d.day) for d in ordinary_days(pump, [], per_pump=20))


def test_training_stops_a_week_before_scoring_starts():
    days = np.arange("2018-01-01", "2021-06-01", dtype="datetime64[D]")
    parts = list(walk_forward(days))
    assert len(parts) == len(STEPS) - 1
    for past, now in parts:
        assert (days[now].min() - days[past].max()).astype(int) > EMBARGO_DAYS
        assert days[now].max() < np.datetime64(TEST_FROM)
    assert STEPS[-1] == TEST_FROM > date(2020, 1, 1)
