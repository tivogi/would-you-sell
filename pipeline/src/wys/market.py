"""Whole months of a whole market, judged by the detector exactly as it was published.

A balanced sample says how well pumps are told apart. It cannot say how many alarms a day somebody
would get, nor how many of them would be true, because the rare thing is the pump. This can.
"""

import re
import urllib.parse
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from contextlib import suppress
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import numpy as np
import polars as pl

from wys.corpus import CoinDay
from wys.dataset import Studied, study, whole_flow
from wys.measure import first_alarms, wrong_alarms
from wys.signals import SECOND, Flow
from wys.trades import MissingDay, _get, fetch_trades, load_trades

LISTING = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
FOLDER = "data/spot/daily/aggTrades/"
MONTHS = {  # chosen by how many pumps the lists have in them, never by the detector
    "busiest": date(2021, 3, 1),
    "ordinary": date(2021, 6, 1),
    "quiet": date(2021, 7, 1),
}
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
            with suppress(
                MissingDay
            ):  # a coin that started this month has no trades the day before
                fetch_trades(f"{file[0]}BTC", file[1].isoformat(), data / "raw")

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
    entrants: dict[str, dict[str, tuple[np.ndarray, float]]],
    announced: list[tuple[str, int]],
    worked: list[tuple[str, int]],
    data: Path,
) -> dict:
    """`announced` has every announcement known. `worked`, the pumps the lists call successful.

    `entrants` gives scores and a threshold for each detector and budget.
    """
    coins, month = set(rows["symbol"]), f"{rows['day'].min():%Y-%m}"
    here = [(c, ms) for c, ms in worked if c in coins and _month(ms) == month]
    calendar = rows["day"].n_unique()

    def one(scores: np.ndarray, threshold: float, look: bool) -> dict:
        alarms = wrong_alarms(first_alarms(rows, scores, threshold))
        with ThreadPoolExecutor(WORKERS) as pool:
            judge = _Judge(announced, data if look else None)
            told = list(pool.map(judge, alarms.iter_rows(named=True)))
        listed = np.array([a["listed"] for a in told], dtype=bool)
        found = [
            any(explained(c, a["opened_ms"], [(c, ms)]) for a in alarms.filter(symbol=c).to_dicts())
            for c, ms in here
        ]
        return {
            "threshold": threshold,
            "alarms": len(told),
            "per_day": len(told) / calendar,
            "listed": int(listed.sum()),
            "precision": float(listed.mean()) if told else 0.0,
            "precision_95": _share_interval(listed, np.array([a["at"][:10] for a in told])),
            "unlisted_per_100_coin_days": 100 * int((~listed).sum()) / studied,
            "near_half_hour_unlisted": sum(a["near_half_hour"] and not a["listed"] for a in told),
            "worked_caught": sum(found),
            "each": told,
        }

    return {
        "month": month,
        "coins": len(coins),
        "coin_days": studied,
        "rises": rows["id"].n_unique(),
        "among_all": among_all(rows, data),
        "worked": len(here),
        "detectors": {
            name: {budget: one(scores, at, name == "model") for budget, (scores, at) in use.items()}
            for name, use in entrants.items()
        },
    }


def explained(coin: str, opened_ms: int, announced: list[tuple[str, int]]) -> bool:
    """Was that coin announced shortly before the rise, or just after it?"""
    return any(c == coin and opened_ms - EARLIER <= ms <= opened_ms + LATER for c, ms in announced)


class _Judge:
    """What can be said of one alarm. With `data`, also how the price went on."""

    def __init__(self, announced: list[tuple[str, int]], data: Path | None) -> None:
        self.announced, self.data = announced, data

    def __call__(self, alarm: dict) -> dict:
        opened = alarm["opened_ms"]
        told = {
            "coin": alarm["symbol"],
            "at": datetime.fromtimestamp(opened / 1000, UTC).strftime("%Y-%m-%d %H:%M:%S"),
            "listed": explained(alarm["symbol"], opened, self.announced),
            "near_half_hour": near_half_hour(opened),
        }
        if self.data is None:
            return told
        flow, start_ms = _flow(alarm, self.data / "raw")
        opening = int((opened - start_ms) // SECOND)
        peak = flow.high[opening : opening + PEAK_WITHIN].max() / flow.price[opening - 10] - 1
        return told | {
            "score": round(float(alarm["score"]), 3),
            "pump_shaped": pump_shaped(flow.price, opening),
            "peak": round(float(peak), 3),
        }


def _flow(rise: dict, raw: Path) -> tuple[Flow, int]:
    coin_day = CoinDay(rise["symbol"], rise["day"], None, "market")
    return whole_flow(coin_day, lambda p, d: load_trades(p, d, raw))


def _month(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000, UTC).strftime("%Y-%m")


def _share_interval(hits: np.ndarray, days: np.ndarray, rounds: int = 2000) -> tuple[float, float]:
    if not hits.size:
        return 0.0, 0.0
    rng = np.random.default_rng(0)
    names = np.unique(days)
    groups = [np.flatnonzero(days == d) for d in names]
    shares = []
    for _ in range(rounds):
        pick = np.concatenate([groups[g] for g in rng.integers(len(groups), size=len(groups))])
        shares.append(hits[pick].mean())
    low, high = np.percentile(shares, [2.5, 97.5])
    return float(low), float(high)
