# 02. Playable rounds

**Read first:** `CLAUDE.md`, `docs/ARCHITECTURE.md` ("Rules of the round"), ADR 0002, and the existing modules in `pipeline/src/wys`.

**Build:**

1. `contracts/rounds.schema.json`, strict: unknown fields are rejected.
2. `rounds.py`: purchase five seconds after the announcement, 480 steps of 250 ms, sale one second after the decision, and the three results of the detector (stayed out, sold, held).
3. Ordinary rounds: the steepest minute of a day with no recorded announcement within seven days. Reject moments within five minutes of a round half hour.
4. `candidates.toml` with the chosen rounds and the reason for choosing them.
5. `wys build`, which validates against the schema, writes to a temporary file and renames it.

**Tests that matter:** renaming the coin changes nothing but the name; the detector cannot sell in the same second it decides; two deliberate leaks are caught by the causality check; three kinds of broken documents are rejected.

**Do not:** choose rounds because the detector does well in them.

**Done when:** all tests pass and `uv run wys build` prints ten rounds. Paste the table and explain any round where the detector was wrong.
