import numpy as np

from wys.late import HORIZONS, late_buyers, onset, path_after
from wys.trades import Trades


def test_a_slow_buyer_pays_more_for_the_same_pump():
    steps = np.arange((max(HORIZONS) + 1) * 4) / 4
    # Doubles in twenty seconds, then loses a third of the gain by the end.
    price = 1 + np.clip(steps / 20, 0, 1) - np.clip((steps - 20) / 2640, 0, 1 / 3)
    rows = {(r["delay"], r["horizon"]): r for r in late_buyers(np.array([price, price]))}
    assert rows[0, 900]["median"] > 1.6 and rows[0, 900]["losing"] == 0
    assert rows[20, 900]["median"] < 1 and rows[20, 900]["losing"] == 1


def test_a_pump_without_a_price_before_it_is_left_out():
    trades = Trades(np.array([100_000]), np.array([1.0]), np.array([1.0]))
    assert path_after(90_000, trades) is None
    assert path_after(140_000, trades)[0] == 1.0


def test_the_first_move_can_come_before_the_announced_minute():
    minute = 10_000_000
    ms = np.arange(minute - 900_000, minute + 1_300_000, 1000)
    moved = minute - 40_000
    trades = Trades(ms, np.where(ms < moved, 1.0, 1.5), np.ones(ms.size))
    second, path = onset(minute, trades)
    assert second == -40 and path[0] == 1.5
    flat = Trades(ms, np.ones(ms.size), np.ones(ms.size))
    assert onset(minute, flat) is None


def test_nobody_buys_before_the_crossing_second_is_over():
    minute = 10_000_000
    ms = np.arange(minute - 900_000, minute + 1_300_000, 100)
    jump = minute + 20_600  # in the middle of a second, whose first half still has the old price
    second, path = onset(minute, Trades(ms, np.where(ms < jump, 1.0, 1.5), np.ones(ms.size)))
    assert second == 20
    assert path[0] == 1.5
