# 0001. Use individual trades, not one-minute candles

**Status:** accepted, 2026-12-23

## Context

Candles are easy to download, but in many events the peak falls in the same minute as the announcement. A round made of one-minute candles would be over before the first decision.

## Decision

Use Binance `aggTrades` and build a volume-weighted price every 250 ms.

## Alternatives

- **One-minute candles:** small and simple, unplayable.
- **One-second candles:** playable, but they hide the price actually paid inside each second.

## Consequences

Each event needs a daily file that has to be downloaded, verified and cached. In exchange, every price on screen can be traced to real trades.
