import hashlib
import inspect

import numpy as np
import pytest

from wys import detector
from wys.bars import make_bars
from wys.events import parse_events
from wys.trades import ChecksumError, Trades, verify

HEADER = "symbol,group,date,hour,exchange\n"


def test_same_pump_announced_by_several_groups_counts_once():
    text = HEADER + (
        "VIA,A,2020-05-29,15:59,binance\nVIA,B,2020-05-29,16:00,binance\n"
        "VIA,A,2020-05-29,16:00,binance\nVIA,A,2020-06-30,16:00,binance\n"
        "XYZ,A,2020-05-29,16:00,yobit\n"
    )
    assert [e.id for e in parse_events(text)] == ["VIA-20200529-1559", "VIA-20200630-1600"]


def test_bars_weight_by_volume_and_carry_the_last_price():
    trades = Trades(
        np.array([900, 1000, 1100, 1600]),
        np.array([5.0, 10.0, 20.0, 40.0]),
        np.array([1.0, 3.0, 1.0, 1.0]),
    )
    bars = make_bars(trades, 1000, 2000, 250)
    np.testing.assert_allclose(bars.price, [12.5, 12.5, 40.0, 40.0])
    np.testing.assert_allclose(bars.volume, [50.0, 0.0, 40.0, 0.0])


def test_bars_start_from_the_last_known_price():
    trades = Trades(np.array([900]), np.array([5.0]), np.array([1.0]))
    np.testing.assert_allclose(make_bars(trades, 1000, 1500, 250).price, [5.0, 5.0])


def test_corrupt_download_is_rejected():
    verify(b"ok", hashlib.sha256(b"ok").hexdigest() + "  file.zip")
    with pytest.raises(ChecksumError):
        verify(b"broken", hashlib.sha256(b"ok").hexdigest() + "  file.zip")


def test_detector_cannot_know_the_coin():
    """It takes prices and volume only. A rule keyed on a coin name has nothing to read."""
    for function in (detector.features, detector.alerts, detector.first_alert):
        assert set(inspect.signature(function).parameters) <= {"bars", "rule", "since"}
    assert "symbol" not in inspect.getsource(detector)
