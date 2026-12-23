# 05. Honest evaluation

**Read first:** `docs/ARCHITECTURE.md`, ADR 0003, `.claude/skills/mle-workflow`, and `pipeline/src/wys/detector.py`.

**Question:** how fast and how reliably can a pump be noticed without seeing the future, and does a learned model beat the simple rule?

**Build:**

1. A dataset of whole days: every event day, plus ordinary days of the same coins away from any announcement.
2. A split by date. Train on the oldest, choose thresholds on the middle, and open the newest part once. A day belongs to one part only.
3. For the rule and for LightGBM with the same features: share of pumps detected within 5, 15 and 60 seconds, median delay, false alarms per day, and an interval from resampling days.
4. `wys evaluate`, which writes `docs/EVALUATION.md` with the numbers, the dates, the commit and the command.
5. A decision record: keep the rule or replace it. The model must win on false alarms at the same delay.

**Do not:** tune anything after opening the newest part, report accuracy (almost every second is ordinary), or hide a bad result.

**Done when:** the command reproduces the document from an empty cache, every feature passes `assert_causal`, and you list five errors with their charts and a likely cause for each.
