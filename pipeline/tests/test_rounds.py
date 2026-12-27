import copy

import jsonschema
import numpy as np
import pytest

from wys.cli import load_schema, to_document
from wys.rounds import (
    BEFORE,
    BUY_DELAY,
    DELAY_STEPS,
    HOUR,
    LATER,
    REST_STEP,
    STEPS,
    NotPlayable,
    build_round,
    hour_before,
    looks_scheduled,
)
from wys.trades import Trades

MOMENT = 1_600_000_000_000  # 2020-09-13 12:26:40 UTC


def market(jump_at: float | None, size: float = 0.05, seconds: int = 1300) -> Trades:
    """One trade every 100 ms around MOMENT. The price climbs for ten seconds from `jump_at`."""
    rng = np.random.default_rng(5)
    ms = MOMENT - 300_000 + np.arange(seconds * 10) * 100
    t = (ms - MOMENT) / 1000
    price = np.exp(rng.normal(0, 0.0002, ms.size))
    amount = rng.exponential(1, ms.size)
    if jump_at is not None:
        price *= np.exp(np.clip(t - jump_at, 0, 10) * size)
        amount[(t >= jump_at) & (t < jump_at + 20)] *= 300
    return Trades(ms, price, amount, rng.random(ms.size) < 0.5)


def test_you_pay_the_price_five_seconds_after_the_start():
    r = build_round("AAA", MOMENT, market(20))
    assert r.bought_ms == MOMENT + BUY_DELAY * 1000
    assert r.price.size == STEPS and r.price[0] == 1.0


def test_you_see_what_happened_while_your_order_was_on_its_way():
    r = build_round("AAA", MOMENT, market(1))
    assert r.climb.size == (BEFORE + BUY_DELAY) * 4
    assert r.climb[0] == pytest.approx(np.exp(-4 * 0.05), 0.01)  # it had been climbing for 4 s
    assert r.climb[-1] < 1


def test_renaming_the_coin_changes_nothing_but_the_name():
    trades = market(20)
    a = build_round("AAA", MOMENT, trades, alarm_ms=MOMENT + 9000)
    b = build_round("SQUIDGAME", MOMENT, trades, alarm_ms=MOMENT + 9000)
    np.testing.assert_array_equal(a.price, b.price)
    assert (a.alert_index, a.skipped) == (b.alert_index, b.skipped)


def test_detector_sells_one_second_after_it_decides():
    r = build_round("AAA", MOMENT, market(20), alarm_ms=MOMENT + 25_000)
    assert r.alert_index == 20 * 4  # you bought at 5 s and the alarm rang at 25 s
    assert r.detector_result == r.price[r.alert_index + DELAY_STEPS]


@pytest.mark.parametrize("seconds", [-20, 2, 5])
def test_detector_stays_out_when_the_alarm_came_before_you_bought(seconds):
    r = build_round("AAA", MOMENT, market(-10), alarm_ms=MOMENT + seconds * 1000)
    assert r.skipped and r.detector_result == 1.0
    told = r.as_json()["detector"]
    assert (told["action"], told["index"]) == ("skipped", (seconds - BUY_DELAY) * 4)


def test_only_the_seconds_on_screen_are_told():
    """Ten seconds before the rise to two minutes after buying. A second is known when it ends."""
    watched = [(MOMENT - 30_000, [0.1] * 60), (MOMENT + 100_000, [0.2] * 60)]
    first, second = build_round("AAA", MOMENT, market(20), watched=watched).watched
    assert (first[0], len(first[1])) == ((-9 - BUY_DELAY) * 4, 39)
    assert (second[0], len(second[1])) == ((100 - BUY_DELAY) * 4, 25)
    assert not build_round("AAA", MOMENT, market(20), watched=[(MOMENT - 90_000, [0.1])]).watched


@pytest.mark.parametrize("alarm", [None, MOMENT + 124_500])
def test_detector_holds_when_it_has_no_time_to_sell(alarm):
    r = build_round("AAA", MOMENT, market(None), alarm_ms=alarm)
    assert not r.skipped and r.alert_index is None
    assert r.detector_result == r.later  # the same rule as for the player


def test_a_coin_nobody_had_traded_is_rejected():
    late = market(20)
    keep = late.ms > MOMENT + 10_000
    trades = Trades(late.ms[keep], late.price[keep], late.amount[keep], late.bought[keep])
    with pytest.raises(NotPlayable):
        build_round("AAA", MOMENT, trades)


def test_the_ending_is_the_price_fifteen_minutes_later():
    trades = market(200)
    r = build_round("AAA", MOMENT, trades)
    bought, end = np.searchsorted(trades.ms, [r.bought_ms, r.bought_ms + LATER * 1000])
    assert r.later == pytest.approx(trades.price[end] / trades.price[bought], 0.01)
    assert r.rest.size == (LATER - STEPS // 4) // REST_STEP


def test_who_bought_before_is_measured_against_a_usual_hour():
    hours = np.arange(23, -1, -1)
    ms = MOMENT - (hours * HOUR + 1800) * 1000
    amount = np.where(hours == 0, 50.0, 1.0)
    price = np.where(hours == 0, 0.5, 1.0)
    trades = Trades(ms, price, amount, np.ones(24, dtype=bool))
    found = hour_before(trades, MOMENT, paid=2.0)
    assert (found.times_usual, found.price) == (25.0, 0.25)
    sold = Trades(ms, price, amount, np.zeros(24, dtype=bool))
    assert hour_before(sold, MOMENT, paid=2.0) is None


@pytest.mark.parametrize(
    ("clock", "scheduled"), [("59:25", True), ("28:00", True), ("04:59", True), ("12:56", False)]
)
def test_rises_near_a_round_hour_may_be_unlisted_pumps(clock, scheduled):
    minutes, seconds = map(int, clock.split(":"))
    hour = 1_600_002_000_000 // 3_600_000 * 3_600_000
    assert looks_scheduled(hour + (minutes * 60 + seconds) * 1000) is scheduled


MEASURED = {
    "late": {"pumps": 300, "losing": 0.6, "losingAtOnce": 0.5},
    "detector": {"caught": 0.8, "falsePer100Days": 5.0, "wait": 1.0, "threshold": 0.7},
}
SOURCES = {"dataset_commit": "abc", "ardia": {"commit": "def"}}


def test_contract_accepts_real_rounds_and_rejects_broken_ones():
    watched = [(MOMENT + 1000, [0.1] * 24 + [0.9] * 36)]
    alarm = {"alarm_ms": MOMENT + 25_000, "watched": watched, "times_usual": 300.0}
    pump = build_round("AAA", MOMENT, market(20), announced_ms=MOMENT, **alarm)
    plain = build_round("BBB", MOMENT, market(None), watched=[(MOMENT + 1000, [0.1] * 60)])
    document = to_document([pump, plain] * 3, pump, MEASURED, SOURCES)
    assert [r["detector"]["action"] for r in document["rounds"][:2]] == ["sold", "held"]
    assert [r["kind"] for r in document["rounds"][:2]] == ["pump", "ordinary"]

    after = document["rounds"][0]["detector"] | {
        "action": "skipped",
        "index": 3,
    }  # an alarm that came later cannot keep it out
    for path, value in (("price", [1.0]), ("announcedAt", None), ("detector", after)):
        broken = copy.deepcopy(document)
        broken["rounds"][0][path] = value
        with pytest.raises(jsonschema.ValidationError):
            jsonschema.validate(broken, load_schema())
