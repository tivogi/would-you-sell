# 0005. How the learned detector is judged, written before opening the test

**Status:** accepted, 2026-12-23. The result was added after the commit that fixed this protocol.

## Context

The fixed rule works, but nobody had measured how often it is wrong. A learned model could do better, and it is also the easiest place to fool oneself: 478 pumps are few, most seconds are quiet, and trying things until a test looks good is the same as training on it.

## Decision

1. **Question.** Given a price that has just broken its ten-minute high by 1% with unusual volume, is it a coordinated pump or an ordinary rise? A loose trigger proposes cases and a model accepts or rejects them, which trading desks call meta-labelling.
2. **Data.** Two public lists of announcements: 318 pumps from La Sapienza and 160 more from Ardia and Bluteau. For each pump, six ordinary days of the same coin, within 90 days and at least a week from any known announcement on any exchange. Days are chosen without looking at prices.
3. **Split.** Development ends in September 2020. The test starts in October 2020. A week is dropped on each side.
4. **Choice.** Walk-forward in five steps, with a one-week embargo. Highest PR-AUC wins, and a single model is preferred over a blend when they are within 0.01.
5. **Headline.** ROC-AUC 15 seconds after the start, on the test, with an interval from resampling days. The test is scored once.
6. **Clock.** The distance to the nearest half hour is reported apart. It recognises a habit, not a pump.
7. **Thresholds.** Two, fixed in development: 1 and 5 false alarms per 100 coin-days.
8. **Replacement.** The model replaces the rule only if, on the test, it catches more pumps at the same or fewer false alarms.

## Alternatives

- **Random split.** Neighbouring seconds of the same pump would land on both sides.
- **Oversampling pumps (SMOTE).** It invents cases by mixing real ones from different dates. Class weights do the same job without inventing anything.
- **Scoring every second.** ROC-AUC would be close to 1 for any detector, because almost all seconds are quiet.
- **A deep network.** With 330 pumps to learn from, it would memorise them.

## Result, added after opening the test

| On the newest dates | Pumps caught | False alarms per 100 coin-days |
|---|---|---|
| Model, budget of 1 | 80% | 1.4 |
| Model, budget of 5 | 88% | 5.5 |
| Fixed rule | 76% | 23.8 |

The model catches more pumps with fewer false alarms at both thresholds, so by point 8 it replaces the rule.

Three things learned on the way:

- **The kind of model matters little.** Boosted trees, randomised trees and a logistic regression end within 0.01 of ROC-AUC. The signals and the clean comparison do the work.
- **No kind of signal is essential.** Removing price, value, trade count or order flow costs less than 0.01. They tell the same story in different ways.
- **One flaw in the measurement was found afterwards and left as it is.** Each pump is judged only in the first minute after its first sharp rise. If the real climb starts later, it counts as missed. Fixing it now, after seeing the test, would raise the score, so it is written down in [ERRORS.md](../ERRORS.md) instead.

## Corrections, 2026-12-24

Two outside reviewers repeated these numbers. What they found is written here instead of changing what is above.

- **The headline moved after opening the test.** Point 5 named ROC-AUC, and it came out at 0.967. One signal alone gets 0.959 on the same cases, so the number says little. The first page now leads with pumps caught and false alarms, the measure of points 7 and 8. That is a change made after seeing the result, and the report says so.
- **The simple rival was not the best one.** The first report compared the model with one number chosen by hand. Now every signal is tried alone on development dates. The best one catches 73% at 1.9 false alarms, and the intervals overlap. What the model still wins clearly is time: a median of 3 seconds against 11.
- **The published signals were compared unfairly**, at one moment and without their clock. With the same tools and the clock on both sides, they are as good as these.
- **Whole months were one month, the one with most pumps.** Two more, an ordinary one and a quiet one, bring the alarms on a list from 16% down to 9% overall.
