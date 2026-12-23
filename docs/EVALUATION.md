# Evaluation

Written by `uv run --group model wys evaluate --open-test` at commit `760772e`. Every number also lives in [evaluation.json](evaluation.json).

## Result

**ROC-AUC 0.967** (95% interval 0.943 to 0.985) at telling a coordinated pump from an ordinary sharp rise, 15 seconds after it starts. Measured on 128 pumps and 2134 ordinary rises from 2020-10-08 to 2022-04-17, dates that were never used to build or tune anything. The fixed rule it replaces scores 0.858.

The comparison is hard on purpose. Every case, pump or not, is a price that has just broken its ten-minute high by 1% or more with unusual volume. Quiet seconds are left out: including them pushes any detector close to 1 without making it better.

## At each moment

Highest score since the rise began, so an alarm that rang stays rung.

| Seconds after the start | Model ROC-AUC | Model PR-AUC | Rule ROC-AUC | Rule PR-AUC |
|---|---|---|---|---|
| 0 | 0.951 | 0.771 | 0.819 | 0.567 |
| 2 | 0.957 | 0.805 | 0.842 | 0.653 |
| 5 | 0.963 | 0.824 | 0.849 | 0.669 |
| 10 | 0.966 | 0.843 | 0.852 | 0.674 |
| 15 | 0.967 | 0.852 | 0.858 | 0.677 |
| 20 | 0.968 | 0.858 | 0.857 | 0.677 |
| 30 | 0.969 | 0.865 | 0.860 | 0.686 |
| 45 | 0.970 | 0.876 | 0.865 | 0.687 |
| 59 | 0.973 | 0.879 | 0.866 | 0.691 |

PR-AUC depends on how common pumps are in the sample. Here they are 6% of the cases. In a live market they would be far rarer.

## In use

![Pumps caught by false alarms allowed](img/trade-off.svg)

Two thresholds were fixed during development, one per false-alarm budget. This is what they did on the newest dates.

| | Pumps caught | Caught within 5 s | Median wait | False alarms per 100 coin-days |
|---|---|---|---|---|
| Model, budget of 1 | 80% | 58% | 3 s | 1.4 |
| Model, budget of 5 | 88% | 78% | 1 s | 5.5 |
| Fixed rule | 76% | 70% | 1 s | 23.8 |

Shares are over the 131 announced pumps whose price rose 5% or more. Over all 146 announcements, including those that failed to move the price, the model with a budget of 5 catches 79%. Rises that never opened a case count as missed.

| Rise after the announcement | Pumps | Caught |
|---|---|---|
| 0% to 5% | 15 | 0% |
| 5% to 10% | 16 | 50% |
| 10% to 30% | 43 | 86% |
| 30% or more | 72 | 97% |

By list: 40 of 45 from La Sapienza and 75 of 101 from Ardia and Bluteau.

## Can the probability be believed?

Brier score 0.016, against 0.053 for always answering the average.

| Chance given | Cases | Said, on average | Were pumps |
|---|---|---|---|
| 0% to 10% | 2080 | 1% | 1% |
| 10% to 50% | 73 | 23% | 21% |
| 50% to 90% | 14 | 75% | 79% |
| 90% to 100% | 95 | 98% | 92% |

## Is it cheating?

Two checks that a detector with a hidden shortcut would fail.

- **Same coins, same days, more than three hours before the pump.** With the looser threshold it raises the alarm in 2 of 301 sharp rises. It has not learned which days or coins are suspicious.
- **Shuffled answers.** Trained on labels in random order, it scores 0.45, which is guessing.

Every signal is also recomputed with the future replaced by nonsense (`tests/test_signals.py`). None of them may change.

## How it was chosen

Only with dates before 2020-10-01. Each score comes from a model trained on what happened at least a week earlier (walk-forward, five steps, one-week embargo). Cases run from 2018-09-01 to 2020-09-23.

| Development only | ROC-AUC | PR-AUC |
|---|---|---|
| LightGBM | 0.966 | 0.878 |
| Extra trees | 0.968 | 0.881 |
| Logistic regression | 0.961 | 0.842 |
| Blend of the three | 0.967 | 0.885 |
| Extra trees and the clock | 0.978 | 0.921 |
| Fixed rule | 0.903 | 0.754 |

What each kind of signal is worth, removing one at a time from the chosen model:

| Removed | ROC-AUC | PR-AUC |
|---|---|---|
| Price | 0.963 | 0.861 |
| Amount traded | 0.968 | 0.885 |
| Number of trades | 0.966 | 0.877 |
| Who is in a hurry | 0.967 | 0.874 |

**The clock.** Groups like to act on the hour. Adding the distance to the nearest half hour gives 0.976 on the newest dates. It is not the headline because it learns a habit of these groups, which costs them nothing to change.

## Against published work

[La Morgia et al. (2020)](https://doi.org/10.1109/ICCCN49398.2020.9209660) classify every 25-second slice of the days around a pump, and publish their features. Their method, run here on their data:

| Split | Pumps | Precision | Recall | F1 | ROC-AUC |
|---|---|---|---|---|---|
| Their five folds, dates mixed | 317 | 0.966 | 0.890 | 0.926 | 0.9999 |
| Oldest 70% to train, newest 30% to test | 95 | 0.967 | 0.916 | 0.941 | 0.9999 |

Their method holds when dates are kept apart. Its ROC-AUC is almost 1 because nearly every slice is quiet, and that is why it is not comparable with the headline above. Their labels were also corrected by hand, and ours were not.

## Limits

- An ordinary day is one without a known announcement within a week. Some are probably pumps nobody listed, so real precision may be higher than measured. See [ERRORS.md](ERRORS.md).
- Ardia and Bluteau call an announcement successful when volume jumps. That favours detectors that watch volume.
- One exchange, pairs against bitcoin, 2018 to 2022.
- Trades are historical files. Live, the delay of the connection would be added.
