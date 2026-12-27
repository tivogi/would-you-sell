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
uv run wys late      # what a few seconds cost
uv run --group model wys evaluate    # models on development dates only
uv run --group model wys choose      # picks the rounds by rule, writes chosen.json

cd web
npm ci
npm test
npm run build && npm run e2e         # needs CHROMIUM=<path> or playwright's own browser
node e2e/pictures.ts en              # one picture per state, then e2e/sheet.py
node e2e/film.ts                     # the README film and the link picture
node e2e/film.ts es 390x844          # one picture per second of a visit, to read it as a stranger
```

## Rules

1. The detector receives prices and volume. Never pass it a coin name, a date or an id.
2. Every feature must pass `assert_causal` in `tests/test_no_lookahead.py` or `tests/test_signals.py`. If a change breaks it, fix the feature, not the test.
3. Only `trades.py` touches the network. Every download is checked against a pinned or published hash.
4. `contracts/rounds.schema.json` is the only link between Python and the web. Change the schema first, then both sides.
5. No number goes in the README unless a command in this repo prints it.
6. Data stays out of git. `web/public/rounds.json` is the exception: it is small and derived.
7. The word "scam" is only used for rounds with a recorded announcement.
8. The dates from October 2020 on are open. Do not tune anything with them: a new idea needs new dates, and its question committed first, as in `docs/EVALUATION-ADDENDUM-2.md`.
9. One motion engine: `web/src/glide.ts`. New movement must show data or answer an action.
10. The rounds come from `wys choose`. Never add one by hand.
11. Whatever is read while something moves has at most thirteen words and no jargon. `web/src/captions.ts` decides where it goes.
12. The game rules live in `web/src/game.ts`, pure and without a clock. The screen only draws them.

## Closed files

`docs/evaluation.json`, `docs/EVALUATION.md`, `web/public/rounds.json`, `pipeline/chosen.json`. Commands write them, so `.claude/settings.json` refuses edits by hand.

## Done means

`node check.mjs` ends in "Everything passed", and you show its last lines. `node check.mjs pipeline` runs one part. It is what CI runs. A push to `main` that passes all of it is published at https://tivogi.github.io/would-you-sell/. Tests, lint and types pass; a full round was played on desktop and at 390 px; Spanish and English both read well; the console is clean.

Before committing, `.claude/agents/reviewer.md` reads the change in a new session: whoever wrote it is the worst judge of it.

`.claude/skills` holds guidance copied from ECC (see `.claude/THIRD_PARTY.md`). These rules win if they disagree.
