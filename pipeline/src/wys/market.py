"""One whole month of a whole market, judged by the detector exactly as it was published.

A balanced sample says how well pumps are told apart. It cannot say how many alarms a day somebody
would get, nor how many of them would be true, because the rare thing is the pump. This can.
"""

import re
import urllib.parse
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import numpy as np
import polars as pl

from wys.corpus import CoinDay
from wys.dataset import Studied, study, whole_flow
from wys.learn import matrix, signal_names, so_far
from wys.measure import first_alarms, wrong_alarms
from wys.signals import SECOND, Flow
from wys.trades import MissingDay, _get, fetch_trades, load_trades

LISTING = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
FOLDER = "data/spot/daily/aggTrades/"
MONTH = date(2021, 3, 1)
EARLIER, LATER = 10 * 60_000, 5 * 60_000  # announcements that explain an alarm
PEAK_WITHIN, SETTLED_AFTER = 300, 1800  # seconds
NEAR = 2  # minutes from a round hour or half hour
SAMPLE = 1500  # rises looked at to know how common the shape is
WORKERS = 6


def pairs() -> list[str]:
    """Every coin that ever had a pair against bitcoin on Binance."""
    found, marker = [], ""
    while True:
        query = urllib.parse.urlencode({"delimiter": "/", "prefix": FOLDER, "marker": marker})
        page = _get(f"{LISTING}?{query}").decode()
        found += re.findall(rf"<CommonPrefixes><Prefix>{FOLDER}(\w+)/</Prefix>", page)
        if "<IsTruncated>true" not in page:
            return sorted(p[:-3] for p in found if p.endswith("BTC"))
        marker = re.search(r"<NextMarker>([^<]+)", page).group(1)


def days_with_trades(coin: str, month: date) -> list[date]:
    name = f"{coin}BTC-aggTrades-"
    query = urllib.parse.urlencode({"prefix": f"{FOLDER}{coin}BTC/{name}{month:%Y-%m}"})
    page = _get(f"{LISTING}?{query}").decode()
    return [date.fromisoformat(d) for d in sorted(set(re.findall(rf"{name}([\d-]+)\.zip</", page)))]


def month_of_everything(month: date, data: Path) -> list[CoinDay]:
    """Downloads the month and says which coin-days it has. Safe to interrupt and repeat."""
    coins = pairs()
    with ThreadPoolExecutor(16) as pool:
        have = dict(zip(coins, pool.map(lambda c: days_with_trades(c, month), coins), strict=True))
        days = [CoinDay(c, d, None, "market") for c, found in have.items() for d in found]
        eve = month - timedelta(days=1)

        def get(file: tuple[str, date]) -> None:
            try:
                fetch_trades(f"{file[0]}BTC", file[1].isoformat(), data / "raw")
            except MissingDay:
                pass  # a coin that started this month has no trades the day before

        list(pool.map(get, [(d.symbol, d.day) for d in days] + [(c, eve) for c in have if have[c]]))
    return days


class _Rises:
    """Picklable, so that the worker processes can use it."""

    def __init__(self, data: Path) -> None:
        self.raw = data / "raw"

    def __call__(self, coin_day: CoinDay) -> Studied | None:
        return study(coin_day, lambda pair, day: load_trades(pair, day, self.raw))


def rises(days: list[CoinDay], cache: Path, data: Path) -> tuple[pl.DataFrame, int]:
    """Every sharp rise of those days, and how many days could be studied."""
    counted = cache.with_suffix(".count")
    if not (cache.exists() and counted.exists()):
        with ProcessPoolExecutor(WORKERS) as pool:
            found = [s for s in pool.map(_Rises(data), days, chunksize=16) if s]
        rows = pl.DataFrame([r for s in found for r in s.rows], infer_schema_length=None)
        rows.write_parquet(cache)
        counted.write_text(str(len(found)))
    return pl.read_parquet(cache), int(counted.read_text())


def pump_shaped(price: np.ndarray, opening: int) -> bool:
    """Up within five minutes, and half of it gone half an hour after the peak."""
    before = price[opening - 10]
    climb = price[opening : opening + PEAK_WITHIN + 1]
    peak = int(np.argmax(climb))
    later = price[min(opening + peak + SETTLED_AFTER, price.size - 1)]
    return bool(climb[peak] - later >= 0.5 * (climb[peak] - before))


class _Shape:
    """Picklable, so that the worker processes can use it."""

    def __init__(self, data: Path) -> None:
        self.raw = data / "raw"

    def __call__(self, rise: dict) -> bool:
        flow, start_ms = _flow(rise, self.raw)
        return pump_shaped(flow.price, int((rise["opened_ms"] - start_ms) // SECOND))


def among_all(rows: pl.DataFrame, data: Path) -> dict[str, float]:
    """How often any sharp rise opens near a half hour, and how often it has that shape."""
    once = rows.unique("id", maintain_order=True).select("symbol", "day", "opened_ms")
    some = once.sample(min(SAMPLE, once.height), seed=0)
    with ProcessPoolExecutor(WORKERS) as pool:
        shaped = list(pool.map(_Shape(data), some.iter_rows(named=True), chunksize=16))
    near = [near_half_hour(ms) for ms in once["opened_ms"]]
    return {"near_half_hour": float(np.mean(near)), "pump_shaped": float(np.mean(shaped))}


def near_half_hour(ms: int) -> bool:
    minute = ms / 60_000 % 30
    return min(minute, 30 - minute) <= NEAR


def replay(
    rows: pl.DataFrame,
    studied: int,
    predict: Callable[[np.ndarray], np.ndarray],
    thresholds: dict[str, float],
    announced: list[tuple[str, int]],
    worked: list[tuple[str, int]],
    data: Path,
) -> dict:
    """`announced` has every announcement known. `worked`, the pumps the lists call successful."""
    scores = so_far(rows, predict(matrix(rows, signal_names(rows))))
    calendar, coins = rows["day"].n_unique(), set(rows["symbol"])
    here = [
        (c, ms) for c, ms in worked if c in coins and _month(ms) == f"{rows['day'].min():%Y-%m}"
    ]
    out = {
        "month": f"{rows['day'].min():%Y-%m}",
        "coins": rows["symbol"].n_unique(),
        "coin_days": studied,
        "rises": rows["id"].n_unique(),
        "among_all": among_all(rows, data),
        "worked": len(here),
        "in_use": {},
    }
    for name, threshold in thresholds.items():
        alarms = wrong_alarms(first_alarms(rows, scores, threshold))
        told = [_judge(a, announced, data) for a in alarms.iter_rows(named=True)]
        days = np.array([a["at"][:10] for a in told])
        listed = np.array([a["listed"] for a in told], dtype=bool)
        shaped = np.array([a["pump_shaped"] for a in told], dtype=bool)
        out["in_use"][name] = {
            "threshold": threshold,
            "alarms": len(told),
            "per_day": len(told) / calendar,
            "listed": int(listed.sum()),
            "precision": float(listed.mean()),
            "precision_95": _share_interval(listed, days),
            "pump_shaped": int(shaped.sum()),
            "listed_or_shaped": int((listed | shaped).sum()),
            "listed_or_shaped_share": float((listed | shaped).mean()),
            "unlisted_per_100_coin_days": 100 * int((~listed).sum()) / studied,
            "near_half_hour": int(sum(a["near_half_hour"] for a in told)),
            "unlisted_with_both": int(
                sum(a["near_half_hour"] and a["pump_shaped"] and not a["listed"] for a in told)
            ),
            "worked_caught": sum(
                any(
                    explained(c, a["opened_ms"], [(c, ms)])
                    for a in alarms.filter(symbol=c).to_dicts()
                )
                for c, ms in here
            ),
            "each": told,
        }
    return out


def explained(coin: str, opened_ms: int, announced: list[tuple[str, int]]) -> bool:
    """Was that coin announced shortly before the rise, or just after it?"""
    return any(c == coin and opened_ms - EARLIER <= ms <= opened_ms + LATER for c, ms in announced)


def _judge(alarm: dict, announced: list[tuple[str, int]], data: Path) -> dict:
    opened = alarm["opened_ms"]
    listed = explained(alarm["symbol"], opened, announced)
    flow, start_ms = _flow(alarm, data / "raw")
    opening = int((opened - start_ms) // SECOND)
    return {
        "coin": alarm["symbol"],
        "at": datetime.fromtimestamp(opened / 1000, UTC).strftime("%Y-%m-%d %H:%M:%S"),
        "score": round(float(alarm["score"]), 3),
        "listed": listed,
        "pump_shaped": pump_shaped(flow.price, opening),
        "near_half_hour": near_half_hour(opened),
        "peak": round(
            float(flow.high[opening : opening + PEAK_WITHIN].max() / flow.price[opening - 10] - 1),
            3,
        ),
    }


def _flow(rise: dict, raw: Path) -> tuple[Flow, int]:
    coin_day = CoinDay(rise["symbol"], rise["day"], None, "market")
    return whole_flow(coin_day, lambda p, d: load_trades(p, d, raw))


def _month(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000, UTC).strftime("%Y-%m")


def _share_interval(hits: np.ndarray, days: np.ndarray, rounds: int = 2000) -> tuple[float, float]:
    rng = np.random.default_rng(0)
    names = np.unique(days)
    groups = [np.flatnonzero(days == d) for d in names]
    shares = []
    for _ in range(rounds):
        pick = np.concatenate([groups[g] for g in rng.integers(len(groups), size=len(groups))])
        shares.append(hits[pick].mean())
    low, high = np.percentile(shares, [2.5, 97.5])
    return float(low), float(high)
