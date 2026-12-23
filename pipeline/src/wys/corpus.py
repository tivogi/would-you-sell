"""Chooses which coin-days to study and which side of the split each one belongs to.

Pure functions. Nothing here looks at prices, so the choice cannot favour a model.
"""

import csv
import io
import random
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta

from wys.events import Event

ARDIA_URL = "https://raw.githubusercontent.com/ArdiaD/PumpDump/{ref}/data/list_pd_events.csv"
SAME_PUMP_MS = 60 * 60 * 1000
CLEAR_DAYS = 7  # an ordinary day is at least this far from any announcement of that coin
SPREAD_DAYS = 90  # and at most this far from the pump it is matched with
EMBARGO_DAYS = 7  # dropped on each side of a split, so neighbours cannot leak across it
TEST_FROM = date(2020, 10, 1)


@dataclass(frozen=True, slots=True)
class CoinDay:
    symbol: str
    day: date
    pump_ms: int | None  # None on an ordinary day
    source: str

    @property
    def id(self) -> str:
        return f"{self.symbol}-{self.day}"


@dataclass(frozen=True, slots=True)
class Announcement:
    symbol: str
    announced_ms: int
    pump_ms: int | None  # minute of the pump when the authors judged it successful


def parse_announcements(text: str) -> list[Announcement]:
    """The list by Ardia and Bluteau (2024), which also records announcements that failed."""
    rows = csv.DictReader(io.StringIO(text.lstrip("\ufeff")))
    return [
        Announcement(
            row["Currency"],
            _ms(row["Date"]),
            _ms(row["pump_date"]) if row["success"] == "1" else None,
        )
        for row in rows
    ]


def pump_days(listed: Iterable[Event], announcements: Iterable[Announcement]) -> list[CoinDay]:
    """Both lists together. The same pump on both lists is kept once, from the first list."""
    kept = [(e.symbol, e.announced_ms, "sapienza") for e in listed]
    successful = [a for a in announcements if a.pump_ms is not None]
    for a in sorted(successful, key=lambda a: (a.pump_ms, a.symbol)):
        if not any(s == a.symbol and abs(a.pump_ms - ms) <= SAME_PUMP_MS for s, ms, _ in kept):
            kept.append((a.symbol, a.pump_ms, "ardia"))
    days = [CoinDay(symbol, _day(ms), ms, source) for symbol, ms, source in kept]
    return sorted(days, key=lambda d: (d.pump_ms, d.symbol))


def failed_days(pumps: Iterable[CoinDay], announcements: Iterable[Announcement]) -> list[CoinDay]:
    """Announcements that did not work, once each. Late posts about a pump that worked are not."""
    worked = [(p.symbol, p.pump_ms) for p in pumps]
    kept: list[CoinDay] = []
    failed = (a for a in announcements if a.pump_ms is None)
    for a in sorted(failed, key=lambda a: (a.announced_ms, a.symbol)):
        known = worked + [(k.symbol, k.pump_ms) for k in kept]
        if not any(s == a.symbol and abs(a.announced_ms - ms) <= SAME_PUMP_MS for s, ms in known):
            kept.append(CoinDay(a.symbol, _day(a.announced_ms), a.announced_ms, "failed"))
    return kept


def ordinary_days(
    pumps: list[CoinDay], announced: Iterable[tuple[str, int]], per_pump: int
) -> list[CoinDay]:
    """Days of the same coins, close in time, with no known announcement within a week.

    Matching by coin and period stops a model from winning by learning which coins get pumped.
    """
    blocked: dict[str, set[date]] = {}
    for symbol, ms in [*announced, *((p.symbol, p.pump_ms) for p in pumps)]:
        blocked.setdefault(symbol, set()).add(_day(ms))
    taken: set[tuple[str, date]] = set()
    found = []
    for pump in pumps:
        near = blocked[pump.symbol]
        offsets = [o for o in range(-SPREAD_DAYS, SPREAD_DAYS + 1) if abs(o) > CLEAR_DAYS]
        random.Random(pump.id).shuffle(offsets)
        chosen = 0
        for offset in offsets:
            day = pump.day + timedelta(days=offset)
            if chosen == per_pump:
                break
            if (pump.symbol, day) in taken or in_test(day) != in_test(pump.day):
                continue
            if any(abs((day - other).days) <= CLEAR_DAYS for other in near):
                continue
            taken.add((pump.symbol, day))
            found.append(CoinDay(pump.symbol, day, None, "ordinary"))
            chosen += 1
    return found


def in_test(day: date) -> bool:
    return day >= TEST_FROM


def _day(ms: int) -> date:
    return datetime.fromtimestamp(ms / 1000, UTC).date()


def _ms(stamp: str) -> int:
    return int(datetime.fromisoformat(stamp).timestamp() * 1000)
