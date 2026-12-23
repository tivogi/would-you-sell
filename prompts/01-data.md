# 01. Data and detector

**Read first:** `CLAUDE.md`, `docs/ARCHITECTURE.md`, ADR 0001 and 0003.

**Build**, inside `pipeline/`, with Python 3.12 and uv:

1. `events.py`: parse the labelled pump list, keep Binance, and merge announcements of the same coin less than ten minutes apart into the first one.
2. `trades.py`: download the daily `aggTrades` file of a pair, verify it against the hash Binance publishes, cache it, and return arrays sorted by time. Some files use microseconds. This is the only module with network access.
3. `bars.py`: volume-weighted price and traded value per fixed step, carrying the last price forward.
4. `detector.py`: robust scores of rise and volume against the previous thirty minutes, with a five-second gap, and the first alert.

**Do not:** use pandas, pass a coin name to the detector, or write a loader that skips the hash.

**Write the tests first:** duplicates, volume weighting, carried price, altered download, features identical when the future is hidden, and a quiet market that never alerts.

**Done when:** `uv run pytest`, `uv run ruff check .` and `uv run ruff format --check .` pass, and one real event was run from download to alert. Paste the output.
