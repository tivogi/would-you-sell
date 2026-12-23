"""What an observer can know at a given second, computed from trades up to that second.

Two steps. `openings` marks every sharp rise, on purpose too many of them. `describe` measures
one opening at a chosen moment. A model then decides which openings are pumps.
"""

from dataclasses import dataclass

import numpy as np

from wys.trades import Trades

SECOND = 1000
DAY = 86_400
WARM_UP = DAY  # every opening is compared with a full day before it
WATCH = 60  # an opening is followed for one minute


@dataclass(frozen=True, slots=True)
class Flow:
    """One value per second."""

    price: np.ndarray  # volume-weighted, carried forward when nobody trades
    high: np.ndarray
    value: np.ndarray  # traded, in bitcoin
    bought: np.ndarray  # the part started by impatient buyers
    trades: np.ndarray
    rush: np.ndarray  # purchases that swept several price levels in the same millisecond


def make_flow(trades: Trades, start_ms: int, seconds: int) -> Flow:
    inside = (trades.ms >= start_ms) & (trades.ms < start_ms + seconds * SECOND)
    ms, price, amount = trades.ms[inside], trades.price[inside], trades.amount[inside]
    buy = trades.bought[inside]
    slot = (ms - start_ms) // SECOND
    value = price * amount

    def total(weights: np.ndarray) -> np.ndarray:
        return np.bincount(slot, weights=weights, minlength=seconds)

    value_s, units_s = total(value), total(amount)
    high = np.full(seconds, -np.inf)
    np.maximum.at(high, slot, price)
    buy_ms, sizes = np.unique(ms[buy], return_counts=True)
    swept = buy_ms[sizes > 1]
    rush = np.bincount((swept - start_ms) // SECOND, minlength=seconds)

    traded = units_s > 0
    average = np.divide(value_s, units_s, out=np.full(seconds, np.nan), where=traded)
    carried = _carry(average, traded)
    return Flow(
        price=carried,
        high=np.where(traded, high, carried),
        value=value_s,
        bought=total(value * buy),
        trades=np.bincount(slot, minlength=seconds).astype(float),
        rush=rush.astype(float),
    )


def _carry(values: np.ndarray, known: np.ndarray) -> np.ndarray:
    last = np.maximum.accumulate(np.where(known, np.arange(values.size), -1))
    return np.where(last >= 0, values[last], np.nan)


# --- openings -------------------------------------------------------------------------------

MIN_RISE = 0.01  # above the highest price of the previous ten minutes
MIN_BUSY = 5.0  # times the usual value traded in five seconds
QUIET_PAST = 600


def openings(flow: Flow) -> np.ndarray:
    """Seconds where a sharp rise begins. At most one per minute, so nothing is counted twice."""
    reference = _shift(_rolling_max(flow.high, QUIET_PAST), 5, np.inf)
    rise = flow.price / reference - 1
    usual = _window_sum(flow.value, DAY) / DAY * 5
    with np.errstate(invalid="ignore"):
        sharp = (rise >= MIN_RISE) & (_window_sum(flow.value, 5) >= MIN_BUSY * usual)
        sharp &= _window_sum(flow.trades, 5) >= 2
    sharp[:WARM_UP] = False
    found: list[int] = []
    for second in np.flatnonzero(sharp):
        if not found or second >= found[-1] + WATCH:
            found.append(int(second))
    return np.array(found, dtype=int)


# --- description ----------------------------------------------------------------------------

SPANS = (5, 15, 60)


def describe(flow: Flow, opening: int, second: int) -> dict[str, float]:
    """Everything known at `second` about a rise that began at `opening`.

    What is usual for the coin comes from the day before the opening and stays fixed, so a pump
    cannot raise its own bar. The coin name, its price and the date are not included.
    """
    start, stop = opening - DAY, opening - 60  # the last minute may already be part of the pump
    now = second + 1
    price = flow.price[second]
    minutes = (stop - start) // 60
    first = stop - minutes * 60
    per_minute = flow.value[first:stop].reshape(minutes, 60).sum(1)
    minute_price = np.log(flow.price[first:stop].reshape(minutes, 60)[:, -1])
    moves = np.diff(minute_price[~np.isnan(minute_price)])
    usual_move = max(float(np.std(moves)) if moves.size else 0.0, 1e-4)
    largest_move = max(float(moves.max()) if moves.size else 0.0, 1e-4)
    seconds = stop - start
    usual = {
        "value": flow.value[start:stop].sum() / seconds,
        "trades": flow.trades[start:stop].sum() / seconds,
        "rush": flow.rush[start:stop].sum() / seconds,
    }

    out: dict[str, float] = {"elapsed": float(second - opening)}
    before = flow.high[opening - 5 - QUIET_PAST : opening - 5].max()
    out["rise_over_recent_high"] = np.log(price / before)
    for span in (*SPANS, 300, 3600):
        out[f"rise_{span}s"] = _log_ratio(price, flow.price[now - 1 - span])
    out["rise_day"] = _log_ratio(price, flow.price[start])
    out["rise_60s_vs_usual"] = out["rise_60s"] / usual_move
    out["rise_60s_vs_largest"] = out["rise_60s"] / largest_move
    out["below_day_high"] = np.log(price / np.nanmax(flow.high[start:stop]))
    out["fall_from_top"] = np.log(price / flow.high[opening - 5 : now].max())

    for span in SPANS:
        recent = slice(now - span, now)
        for name, normal in usual.items():
            total = getattr(flow, name)[recent].sum()
            out[f"{name}_{span}s"] = np.log1p(total / span / max(normal, 1e-9))
        value = flow.value[recent].sum()
        out[f"bought_{span}s"] = flow.bought[recent].sum() / value if value > 0 else 0.5
        out[f"active_{span}s"] = float(np.mean(flow.trades[recent] > 0))
    out["rush_count_60s"] = flow.rush[now - 60 : now].sum()
    out["trades_count_60s"] = np.log1p(flow.trades[now - 60 : now].sum())
    out["value_vs_busiest_minute"] = _log_ratio(
        flow.value[now - 60 : now].sum(), max(per_minute.max(), 1e-9)
    )
    out["size_vs_usual"] = _log_ratio(
        _mean_size(flow, now - 15, now), _mean_size(flow, start, stop)
    )
    out["rise_per_value"] = out["rise_60s"] / max(out["value_60s"], 0.1)

    for name, span in (("ten_minutes", 600), ("hour", 3600)):  # quiet accumulation beforehand
        earlier = slice(opening - span, opening - 10)
        value = flow.value[earlier].sum()
        out[f"value_{name}_before"] = np.log1p(value / span / max(usual["value"], 1e-9))
        out[f"bought_{name}_before"] = flow.bought[earlier].sum() / value if value > 0 else 0.5
    out["rise_hour_before"] = _log_ratio(flow.price[opening - 10], flow.price[opening - 3600])
    out["usual_move"] = usual_move
    out["usual_value"] = np.log(max(usual["value"], 1e-9))
    out["quiet_minutes"] = float(np.mean(per_minute == 0))
    return out


def minutes_from_half_hour(ms: int) -> float:
    """Signed distance to the nearest :00 or :30, when groups like to act. Optional signal."""
    minutes = ms / 60_000 % 30
    return minutes if minutes < 15 else minutes - 30


def _mean_size(flow: Flow, start: int, stop: int) -> float:
    return flow.value[start:stop].sum() / max(flow.trades[start:stop].sum(), 1.0)


def _log_ratio(a: float, b: float) -> float:
    return float(np.log(max(a, 1e-12) / max(b, 1e-12))) if np.isfinite(b) else 0.0


def _window_sum(values: np.ndarray, width: int) -> np.ndarray:
    """Sum of the last `width` values, the current one included."""
    total = np.concatenate([[0.0], np.cumsum(values)])
    out = total[1:].copy()
    out[width:] = total[width + 1 :] - total[1:-width]
    return out


def _rolling_max(values: np.ndarray, width: int) -> np.ndarray:
    """Largest of the last `width` values, doubling the covered span at each pass."""
    out = np.where(np.isnan(values), -np.inf, values)
    covered = 1
    while covered < width:
        step = min(covered, width - covered)
        out[step:] = np.maximum(out[step:], out[:-step].copy())
        covered += step
    return out


def _shift(values: np.ndarray, by: int, fill: float) -> np.ndarray:
    return np.concatenate([np.full(by, fill), values[:-by]])
