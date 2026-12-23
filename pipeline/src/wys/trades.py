"""Downloads the public inputs and verifies their checksums. The only module with network access."""

import hashlib
import io
import time
import urllib.error
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np

BASE = "https://data.binance.vision/data/spot/daily/aggTrades"
ATTEMPTS = 4


class ChecksumError(RuntimeError):
    pass


class MissingDay(RuntimeError):
    """Binance does not publish trades for that coin on that day."""


@dataclass(frozen=True, slots=True)
class Trades:
    ms: np.ndarray
    price: np.ndarray
    amount: np.ndarray
    bought: np.ndarray | None = None  # True when the impatient side was the buyer


def load_trades(pair: str, day: str, cache: Path) -> Trades:
    return parse_trades(fetch_trades(pair, day, cache).read_bytes())


def fetch_trades(pair: str, day: str, cache: Path) -> Path:
    """Downloads one coin-day unless it is cached. Days without a file are remembered too."""
    path = cache / f"{pair}-aggTrades-{day}.zip"
    absent = path.with_suffix(".missing")
    if absent.exists():
        raise MissingDay(path.name)
    if not path.exists():
        url = f"{BASE}/{pair}/{path.name}"
        cache.mkdir(parents=True, exist_ok=True)
        try:
            body = _get(url)
        except MissingDay:
            absent.touch()
            raise
        verify(body, _get(url + ".CHECKSUM").decode())
        part = path.with_suffix(".part")
        part.write_bytes(body)
        part.replace(path)
    return path


def load_event_list(url: str, sha256: str, path: Path) -> str:
    return load_pinned(url, sha256, path).decode("utf-8")


def load_pinned(url: str, sha256: str, path: Path) -> bytes:
    if not path.exists():
        body = _get(url)
        verify(body, sha256)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
    content = path.read_bytes()
    verify(content, sha256)
    return content


def verify(body: bytes, checksum_file: str) -> None:
    expected = checksum_file.split()[0]
    if hashlib.sha256(body).hexdigest() != expected:
        raise ChecksumError("Downloaded file does not match the published checksum")


def parse_trades(body: bytes) -> Trades:
    with zipfile.ZipFile(io.BytesIO(body)) as archive:
        text = archive.read(archive.namelist()[0]).lower()
    if not text[:1].isdigit():  # some archives start with a header
        text = text.partition(b"\n")[2]
    text = text.replace(b"true", b"1").replace(b"false", b"0")
    rows = np.loadtxt(io.BytesIO(text), delimiter=",", usecols=(1, 2, 5, 6), ndmin=2)
    if rows.size == 0:
        rows = np.empty((0, 4))
    ms = rows[:, 2].astype(np.int64)
    if ms.size and ms[0] > 10**14:  # Binance switched spot archives to microseconds in 2025
        ms = ms // 1000
    order = np.argsort(ms, kind="stable")
    # The file says whether the buyer was the patient side; the impatient one is the opposite.
    return Trades(ms[order], rows[order, 0], rows[order, 1], rows[order, 3] == 0)


def join(pieces: list[Trades]) -> Trades:
    return Trades(
        *(np.concatenate([getattr(p, n) for p in pieces]) for n in ("ms", "price", "amount")),
        np.concatenate([p.bought for p in pieces]),
    )


def _get(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "would-you-sell/0.1"})
    for attempt in range(ATTEMPTS):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return response.read()
        except urllib.error.HTTPError as error:
            if error.code == 404:
                raise MissingDay(url) from None
            if attempt == ATTEMPTS - 1:
                raise
        except (urllib.error.URLError, TimeoutError):
            if attempt == ATTEMPTS - 1:
                raise
        time.sleep(1 + attempt)
    raise AssertionError("unreachable")
