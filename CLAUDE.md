# Would you sell?

A real crypto pump replays at its original speed. You choose when to sell and compare yourself with a detector that never sees the future.

Read `docs/ARCHITECTURE.md` before changing data or logic, and `docs/DESIGN.md` before changing anything visible. Decisions live in `docs/adr/`.

## Commands

```
cd pipeline
uv sync --group model
uv run pytest
uv run ruff check . && uv run ruff format --check .
uv run wys build     # writes web/public/rounds.json
uv run wys late      # measures every announced pump
uv run --group model wys evaluate    # models on development dates only
uv run --group model wys alarms      # detector for each round, writes alarms.json
```

## Rules

1. The detector receives prices and volume. Never pass it a coin name, a date or an id.
2. Every feature must pass `assert_causal` in `tests/test_no_lookahead.py` or `tests/test_signals.py`. If a change breaks it, fix the feature, not the test.
3. Only `trades.py` touches the network. Every download is checked against a pinned or published hash.
4. `contracts/rounds.schema.json` is the only link between Python and the web. Change the schema first, then both sides.
5. No number goes in the README unless a command in this repo prints it.
6. Data stays out of git. `web/public/rounds.json` is the exception: it is small and derived.
7. The word "scam" is only used for rounds with a recorded announcement.
8. The dates from October 2020 on have been opened once. Do not tune anything with them: a new idea needs new dates.
9. One motion engine: `ola`. New movement must show data or answer an action.

## Done means

Tests, lint and types pass; a full round was played on desktop and at 390 px; Spanish and English both read well; the console is clean.

`.claude/skills` holds guidance copied from ECC (see `.claude/THIRD_PARTY.md`). These rules win if they disagree.
