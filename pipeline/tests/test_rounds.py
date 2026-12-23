import copy

import jsonschema
import numpy as np
import pytest

from wys.cli import load_schema, to_document
from wys.detector import Rule
from wys.rounds import (
    BUY_DELAY,
    DELAY_STEPS,
    STEPS,
    NotPlayable,
    build_round,
    looks_scheduled,
    steepest_minute,
)
from wys.trades import Trades

RULE = Rule(memory=60)
MOMENT = 1_600_000_000_000  # 2020-09-13 12:26:40 UTC


def market(jump_at: float | None, size: float = 0.05, seconds: int = 600) -> Trades:
    """One trade every 100 ms around MOMENT. The price climbs for ten seconds from `jump_at`."""
    rng = np.random.default_rng(5)
    ms = MOMENT - 300_000 + np.arange(seconds * 10) * 100
    t = (ms - MOMENT) / 1000
    price = np.exp(rng.normal(0, 0.0002, ms.size))
    amount = rng.exponential(1, ms.size)
    if jump_at is not None:
        price *= np.exp(np.clip(t - jump_at, 0, 10) * size)
        amount[(t >= jump_at) & (t < jump_at + 20)] *= 300
    return Trades(ms, price, amount)


def test_you_pay_the_price_five_seconds_after_the_announcement():
    r = build_round("pump", "AAA", MOMENT, market(20), None)
    assert r.bought_ms == MOMENT + BUY_DELAY * 1000
    assert r.price.size == STEPS and r.price[0] == 1.0


def test_renaming_the_coin_changes_nothing_but_the_name():
    trades = market(20)
    a = build_round("pump", "AAA", MOMENT, trades, MOMENT + 9000)
    b = build_round("pump", "SQUIDGAME", MOMENT, trades, MOMENT + 9000)
    np.testing.assert_array_equal(a.price, b.price)
    assert (a.alert_index, a.skipped) == (b.alert_index, b.skipped)


def test_detector_sells_one_second_after_it_decides():
    r = build_round("pump", "AAA", MOMENT, market(20), MOMENT + 25_000)
    assert r.alert_index == 20 * 4  # you bought at 5 s and the alarm rang at 25 s
    assert r.detector_result == r.price[r.alert_index + DELAY_STEPS]


@pytest.mark.parametrize("seconds", [-20, 2, 5])
def test_detector_stays_out_when_the_alarm_came_before_you_bought(seconds):
    r = build_round("pump", "AAA", MOMENT, market(-10), MOMENT + seconds * 1000)
    assert r.skipped and r.alert_index is None and r.detector_result == 1.0


@pytest.mark.parametrize("alarm", [None, MOMENT + 124_500])
def test_detector_holds_when_it_has_no_time_to_sell(alarm):
    r = build_round("ordinary", "AAA", MOMENT, market(None), alarm)
    assert not r.skipped and r.alert_index is None
    assert r.detector_result == r.price[-1]


def test_a_coin_nobody_had_traded_is_rejected():
    late = market(20)
    keep = late.ms > MOMENT + 10_000
    trades = Trades(late.ms[keep], late.price[keep], late.amount[keep])
    with pytest.raises(NotPlayable):
        build_round("pump", "AAA", MOMENT, trades, None)


def test_steepest_minute_finds_the_rise():
    found = steepest_minute(market(20), RULE)
    assert MOMENT + (20 - 51) * 1000 <= found <= MOMENT + 21_000


@pytest.mark.parametrize(
    ("clock", "scheduled"), [("59:25", True), ("28:00", True), ("04:59", True), ("12:56", False)]
)
def test_rises_near_a_round_hour_may_be_unlisted_pumps(clock, scheduled):
    minutes, seconds = map(int, clock.split(":"))
    hour = 1_600_002_000_000 // 3_600_000 * 3_600_000
    assert looks_scheduled(hour + (minutes * 60 + seconds) * 1000) is scheduled


def test_contract_accepts_real_rounds_and_rejects_broken_ones():
    pump = build_round("pump", "AAA", MOMENT, market(20), MOMENT + 25_000)
    plain = build_round("ordinary", "BBB", MOMENT, market(None), None)
    document = to_document([pump, plain], "abc")
    assert [r["detector"]["action"] for r in document["rounds"]] == ["sold", "held"]
    assert document["rounds"][1]["announcedAt"] is None

    for path, value in (("price", [1.0]), ("announcedAt", None), ("detector", {"action": "sold"})):
        broken = copy.deepcopy(document)
        broken["rounds"][0][path] = value
        with pytest.raises(jsonschema.ValidationError):
            jsonschema.validate(broken, load_schema())
