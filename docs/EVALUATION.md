# Evaluation

Written by `uv run --group model wys evaluate --open-test` at commit `abba3c6`. No number here is typed by hand: all of them live in [evaluation.json](evaluation.json).

## Result

With a threshold that raises **1.4 false alarms per 100 days of one coin, the model catches 80%** of the announced pumps that moved the price 5% or more, half of them within 3 seconds. Measured on 128 pumps and 2134 ordinary rises from 2020-10-08 to 2022-04-17, dates that did not build or tune anything.

![Pumps caught by false alarms allowed](img/trade-off.svg)

|  | Pumps caught | False alarms per 100 coin-days | Within 5 s | Median wait |
|---|---|---|---|---|
| **Model, strict** | 80% (74% to 87%) | 1.4 (0.6 to 2.3) | 58% | 3 s |
| One number, strict | 63% (56% to 72%) | 3.1 (1.9 to 4.4) | 44% | 3 s |
| **Model, loose** | 88% (82% to 93%) | 5.5 (3.9 to 7.2) | 78% | 1 s |
| One number, loose | 77% (69% to 85%) | 8.3 (6.2 to 10.6) | 63% | 1 s |
| Fixed rule | 76% (68% to 82%) | 23.8 (19.4 to 28.6) | 70% | 1 s |

"One number" is the value traded in the last 15 seconds against what is usual for that coin, with nothing learned. Its two thresholds were set like the ones of the model: on development dates, for budgets of 1 and 5 false alarms. The fixed rule is the one this project started with. Intervals are 95%, resampling whole days.

How well each one ranks the same cases, 15 seconds after the start:

|  | ROC-AUC | PR-AUC |
|---|---|---|
| **Model** | 0.967 (0.943 to 0.985) | 0.852 (0.779 to 0.909) |
| One number | 0.961 (0.935 to 0.980) | 0.785 (0.705 to 0.852) |
| Published kind of signals | 0.952 (0.924 to 0.974) | 0.796 (0.716 to 0.870) |
| Fixed rule | 0.858 (0.815 to 0.902) | 0.677 (0.598 to 0.756) |

**ROC-AUC flatters every detector here.** Volume alone already ranks these cases at 0.961, so 0.967 says little by itself. What the model earns is in the first table, where a person would use it: more pumps for fewer false alarms, and more of them within five seconds.

PR-AUC depends on how common pumps are. Here they are 6% of the cases, far more than in a real market. The next section has the real proportion.

## A whole month of the whole market

The sample above is chosen, so it cannot say how many alarms would be true. This can: every pair against bitcoin on Binance during 2021-03, 250 coins and 7,832 days of one coin, with 12,475 sharp rises. The model and the thresholds are the same.

| Threshold | Alarms | Per day | On either list | Unlisted, per 100 coin-days |
|---|---|---|---|---|
| Strict | 80 | 2.6 | 13 (16%, 9% to 24%) | 0.9 |
| Loose | 288 | 9.3 | 15 (5%, 3% to 8%) | 3.5 |

**16% of the strict alarms match a known announcement.** That is the lower bound, because no list is complete. They include 11 of the 16 pumps that the lists call successful that month.

**The clock says the lists miss some.** Groups act on the hour or the half hour. Of the 67 strict alarms on neither list, 31 opened within two minutes of one. Among all the sharp rises of the month the share is 14%, so 10 would be expected. The model never sees the clock. Some of them are probably pumps nobody recorded, but this cannot prove which, so all of them count as wrong.

**The shape says nothing.** The plan was to use it as a second hint: a peak within five minutes, and half of the climb given back half an hour later. 68% of the strict alarms have it, and so do 60% of all sharp rises. In these markets most rises end like that, with a group behind them or without one.

Every alarm is in [evaluation.json](evaluation.json) with its coin and its second, to be checked one by one.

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

## Small pumps and announcements that failed

With the loose threshold, over the 146 pumps of the newest dates that the lists call successful. Rises that never opened a case count as missed.

| Rise after the announcement | Pumps | Caught |
|---|---|---|
| 0% to 5% | 15 | 0% |
| 5% to 10% | 16 | 50% |
| 10% to 30% | 43 | 86% |
| 30% or more | 72 | 97% |

By list: 40 of 45 from La Sapienza and 75 of 101 from Ardia and Bluteau.

Most announcements fail. Of the 516 that the second list marks as failed in those dates, 34 rose 5% or more anyway, 32 opened a case, and the model raised the alarm in 1 with the strict threshold and in 2 with the loose one. They are not in the other tables: somebody called them, but nobody came.

## Is the alarm good advice?

In each of those 128 pumps somebody buys 5 seconds after the start, and every sale takes one second. The result is what $1 became, without fees.

| Sell after | Never bought | Median | Mean | Lost money | Worst tenth |
|---|---|---|---|---|---|
| Detector, careful | 67 | 1.00 | 1.02 | 12% | 1.00 |
| Detector, quick | 98 | 1.00 | 1.01 | 5% | 1.00 |
| A fall of 10% |  | 1.01 | 1.06 | 46% | 0.90 |
| 30 seconds |  | 1.03 | 1.08 | 34% | 0.87 |
| 1 minute |  | 1.01 | 1.05 | 43% | 0.86 |
| 2 minutes |  | 1.01 | 1.02 | 45% | 0.82 |
| 15 minutes |  | 0.92 | 0.92 | 70% | 0.69 |

**It avoids losses and gives up gains.** Often it rings before the purchase, so there is nothing to sell. It loses money in 12% of the pumps against 34% for selling at 30 seconds, and it earns less on average (1.02 against 1.08), because it leaves while the price is still climbing.

## What a few seconds cost

The list of announcements gives minutes, not seconds, and in 30% of the 305 pumps the price had already moved before its minute began. So this table counts from the first second in which the price was 3% above normal. The result is what $1 became fifteen minutes later.

| Bought after | Median | Lost money |
|---|---|---|
| 0 s | 1.029 (1.014 to 1.039) | 35% (30% to 41%) |
| 2 s | 0.978 (0.972 to 0.989) | 61% (56% to 67%) |
| 5 s | 0.965 (0.954 to 0.971) | 67% (62% to 72%) |
| 10 s | 0.963 (0.952 to 0.970) | 70% (65% to 75%) |
| 20 s | 0.949 (0.942 to 0.960) | 74% (70% to 79%) |

`wys late` prints the same table counted from the announced minute. There the losses look smaller, because a purchase "at 5 seconds" is sometimes made before the move.

## Can the probability be believed?

Brier score 0.016, against 0.053 for always answering the average. It holds for this sample, not for a live market, where pumps are rarer and every probability should be lower.

| Chance given | Cases | Said, on average | Were pumps |
|---|---|---|---|
| 0% to 10% | 2080 | 1% | 1% |
| 10% to 50% | 73 | 23% | 21% |
| 50% to 90% | 14 | 75% | 79% |
| 90% to 100% | 95 | 98% | 92% |

## Is it cheating?

Two checks that a detector with a hidden shortcut would fail.

- **Same coins, same days, more than three hours before the pump.** With the looser threshold it raises the alarm in 2 of 301 sharp rises. It has not learned which days or coins are suspicious.
- **Shuffled answers.** Trained 10 times on labels in random order, it scores 0.54 on average, from 0.29 to 0.75. Guessing is 0.50. One shuffle can land far from it, because most signals rise and fall together: whatever side it takes by chance, it takes with all of them.

Every signal is also recomputed with the future replaced by nonsense ([test_signals.py](../pipeline/tests/test_signals.py)). None of them may change.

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

[La Morgia et al. (2023)](https://doi.org/10.1145/3561300) classify every 25-second slice of the days around a pump, and publish their features. Their method, run here on their data:

| Split | Pumps | Precision | Recall | F1 | ROC-AUC |
|---|---|---|---|---|---|
| Their five folds, dates mixed | 317 | 0.966 | 0.890 | 0.926 | 0.9999 |
| Oldest 70% to train, newest 30% to test | 95 | 0.967 | 0.916 | 0.941 | 0.9999 |

The paper reports an F1 of 0.945 with five folds, and this rerun stays 0.019 below. The features and the settings of the forest are theirs; the folds and the library version may not be.

Their ROC-AUC is almost 1 because nearly every slice is quiet, so it is not comparable with this report. The fair comparison is the row "Published kind of signals" of the second table: their kind of features and their kind of model on our cases, where every case is a sharp rise. What is new here is that comparison, the split by date with a week in between, and the replay of a whole market.

## What to keep in mind

- **Some questions came after the first look at these dates.** The model, its signals and its thresholds did not change since then. [EVALUATION-ADDENDUM.md](EVALUATION-ADDENDUM.md) says which questions, and was committed before running them.
- An ordinary day is one without a known announcement within a week. Some are probably pumps nobody listed. See [ERRORS.md](ERRORS.md).
- Ardia and Bluteau call an announcement successful when volume jumps. That favours detectors that watch volume, and the one-number baseline most of all.
- One exchange, pairs against bitcoin, 2018 to 2022.
- Trades are historical files. Live, the delay of the connection would be added.
