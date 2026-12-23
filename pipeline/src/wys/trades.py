"""Downloads the public inputs and verifies their checksums. The only module with network access."""

import hashlib
import io
import urllib.error
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np

BASE = "https://data.binance.vision/data/spot/daily/aggTrades"


class ChecksumError(RuntimeError):
    pass


class MissingDay(RuntimeError):
    """Binance does not publish trades for that coin on that day."""


@dataclass(frozen=True, slots=True)
class Trades:
    ms: np.ndarray
    price: np.ndarray
    amount: np.ndarray


def load_trades(pair: str, day: str, cache: Path) -> Trades:
    path = cache / f"{pair}-aggTrades-{day}.zip"
    if not path.exists():
        url = f"{BASE}/{pair}/{path.name}"
        body = _get(url)
        verify(body, _get(url + ".CHECKSUM").decode())
        cache.mkdir(parents=True, exist_ok=True)
        part = path.with_suffix(".part")
        part.write_bytes(body)
        part.replace(path)
    return parse_trades(path.read_bytes())


def load_event_list(url: str, sha256: str, path: Path) -> str:
    if not path.exists():
        body = _get(url)
        verify(body, sha256)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
    verify(path.read_bytes(), sha256)
    return path.read_text("utf-8")


def verify(body: bytes, checksum_file: str) -> None:
    expected = checksum_file.split()[0]
    if hashlib.sha256(body).hexdigest() != expected:
        raise ChecksumError("Downloaded file does not match the published checksum")


def parse_trades(body: bytes) -> Trades:
    with zipfile.ZipFile(io.BytesIO(body)) as archive:
        lines = archive.read(archive.namelist()[0]).decode().splitlines()
    rows = [line.split(",") for line in lines if line[:1].isdigit()]
    ms = np.array([int(r[5]) for r in rows], dtype=np.int64)
    if ms.size and ms[0] > 10**14:  # Binance switched spot archives to microseconds in 2025
        ms = ms // 1000
    order = np.argsort(ms, kind="stable")
    price = np.array([float(r[1]) for r in rows])
    amount = np.array([float(r[2]) for r in rows])
    return Trades(ms[order], price[order], amount[order])


def _get(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "would-you-sell/0.1"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.read()
    except urllib.error.HTTPError as error:
        if error.code == 404:
            raise MissingDay(url) from None
        raise
