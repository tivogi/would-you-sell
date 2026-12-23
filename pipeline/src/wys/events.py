"""Parses the labelled pump list and removes duplicate announcements. Pure functions only."""

import csv
import io
from dataclasses import dataclass
from datetime import UTC, datetime

DATASET_URL = (
    "https://raw.githubusercontent.com/SystemsLab-Sapienza/"
    "pump-and-dump-dataset/{ref}/pump_telegram.csv"
)
SAME_EVENT_MS = 10 * 60 * 1000


@dataclass(frozen=True, slots=True)
class Event:
    symbol: str
    announced_ms: int

    @property
    def day(self) -> str:
        return datetime.fromtimestamp(self.announced_ms / 1000, UTC).strftime("%Y-%m-%d")

    @property
    def id(self) -> str:
        stamp = datetime.fromtimestamp(self.announced_ms / 1000, UTC).strftime("%Y%m%d-%H%M")
        return f"{self.symbol}-{stamp}"


def parse_events(text: str, exchange: str | None = "binance") -> list[Event]:
    """Several groups announce the same pump, often a minute apart. Keep the first of each.

    With `exchange=None`, announcements for every exchange are returned.
    """
    found = sorted(
        {
            Event(row["symbol"], _to_ms(row["date"], row["hour"]))
            for row in csv.DictReader(io.StringIO(text))
            if exchange in (None, row["exchange"].strip().lower())
        },
        key=lambda e: (e.symbol, e.announced_ms),
    )
    unique: list[Event] = []
    for event in found:
        last = unique[-1] if unique else None
        same_coin = last is not None and last.symbol == event.symbol
        if same_coin and event.announced_ms - last.announced_ms <= SAME_EVENT_MS:
            continue
        unique.append(event)
    return unique


def _to_ms(day: str, hour: str) -> int:
    return int(datetime.fromisoformat(f"{day}T{hour}:00+00:00").timestamp() * 1000)
