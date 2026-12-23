import numpy as np

from wys.late import HORIZONS, late_buyers, path_after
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
