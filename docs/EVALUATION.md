# Evaluation

Written by `uv run --group model wys evaluate --open-test` at commit `4262e09`. No number here is typed by hand: all of them live in [evaluation.json](evaluation.json).

## Result

With a threshold that raises **1.4 false alarms per 100 days of one coin, the model catches 80%** of the 131 announced pumps that moved the price 5% or more, half of them within 3 seconds. The pumps and 2,134 ordinary rises go from 2020-10-08 to 2022-04-17, dates that did not build or tune anything.

![Pumps caught by false alarms allowed](img/trade-off.svg)

|  | Development, caught at false alarms | Pumps caught | False alarms per 100 coin-days | Known within 5 s | Median wait |
|---|---|---|---|---|---|
| **Model, strict** | 68% at 1.0 | 80% (74% to 87%) | 1.4 (0.6 to 2.3) | 51% | 3 s |
| One signal, strict | 63% at 1.0 | 73% (65% to 80%) | 1.9 (1.0 to 2.9) | 24% | 11 s |
| Published signals, strict | 71% at 1.0 | 69% (61% to 77%) | 1.3 (0.6 to 2.1) | 21% | 6 s |
| **Model, loose** | 87% at 5.0 | 88% (82% to 93%) | 5.5 (3.9 to 7.2) | 75% | 1 s |
| One signal, loose | 85% at 5.0 | 88% (83% to 93%) | 4.7 (3.2 to 6.4) | 22% | 11 s |
| Published signals, loose | 83% at 5.0 | 76% (70% to 83%) | 4.7 (3.3 to 6.3) | 47% | 3 s |
| Fixed rule | not tuned | 76% (68% to 82%) | 23.8 (19.4 to 28.6) | 69% | 1 s |

"One signal" is a fair rival: every signal the model reads was tried alone, in both directions, and the one that caught most pumps on development dates at each budget was kept. At the strict budget it is the value traded in the last minute against the busiest minute of the day before; at the loose one, the number of trades in the last minute against the usual. "Published signals" are explained [below](#against-published-work). All thresholds come from development dates, for budgets of 1 and 5 false alarms. The fixed rule is the one this project started with. Intervals are 95%, resampling whole days.

**What the model buys is time.** One signal alone catches almost as many pumps: 73% at 1.9 false alarms, with an interval that overlaps the one of the model, and at the loose budget there is no difference at all. But it needs a median of 11 seconds, against 3, and it knows 24% of the pumps within five seconds, against 51%. In a market where five seconds decide who loses, that is the difference.

**The dates matter.** On development the strict threshold caught 68% at 1.0 false alarms, and on the newest dates 80% at 1.4. Pumps changed between one period and the other, so the next one may move the numbers again.

How well each one ranks the same cases, 15 seconds after the start, over the 128 pumps that opened a case:

|  | ROC-AUC | PR-AUC |
|---|---|---|
| **Model** | 0.967 (0.943 to 0.985) | 0.852 (0.779 to 0.909) |
| One signal, the strict one | 0.959 (0.936 to 0.977) | 0.768 (0.697 to 0.833) |
| One signal, the loose one | 0.953 (0.931 to 0.970) | 0.688 (0.597 to 0.770) |
| Published signals | 0.954 (0.928 to 0.975) | 0.787 (0.710 to 0.849) |
| Fixed rule | 0.858 (0.815 to 0.902) | 0.677 (0.598 to 0.756) |
| Model and the clock | 0.976 (0.954 to 0.991) | 0.892 (0.830 to 0.941) |
| Published signals and the clock | 0.987 (0.978 to 0.994) | 0.891 (0.833 to 0.940) |

**ROC-AUC flatters every detector here.** One signal alone already ranks these cases at 0.959, so 0.967 says little by itself. It was the headline that [the protocol](adr/0005-learned-detector.md) had fixed. After seeing this, the first page moved to the pumps caught and the false alarms, and that change was made after opening the test.

PR-AUC depends on how common pumps are. Here they are 6% of the cases, far more than in a real market. The next section has the real proportion.

### With the clock

Groups like to act on the hour, so a detector may also learn the time. It is kept apart because changing that habit costs a group nothing.

|  | Development, caught at false alarms | Pumps caught | False alarms per 100 coin-days | Known within 5 s | Median wait |
|---|---|---|---|---|---|
| Model and the clock, strict | 79% at 1.0 | 83% (77% to 89%) | 1.7 (0.8 to 2.6) | 68% | 1 s |
| Published signals and the clock, strict | 79% at 1.0 | 82% (77% to 88%) | 1.1 (0.5 to 1.8) | 54% | 3 s |
| Model and the clock, loose | 89% at 5.0 | 91% (86% to 95%) | 4.8 (3.4 to 6.4) | 82% | 1 s |
| Published signals and the clock, loose | 90% at 5.0 | 89% (84% to 94%) | 5.4 (3.8 to 7.2) | 85% | 1 s |

**With the clock, the published signals are as good as these.** They catch 82% at 1.1 false alarms, and the model of this project 83% at 1.7. The signals added here help when the time says nothing, and at the strict budget they still give the alarm sooner.

## Three whole months of the whole market

The sample above is chosen, so it cannot say how many alarms would be true. This can: every pair against bitcoin on Binance, every day of the month, with nothing left out. The model and the thresholds are the same. The months were chosen by the lists, never by the detector: 2021-03 ties for the most successful pumps, 2021-06 has the median number and 2021-07 the fewest.

| Month | Coins | Days of one coin | Sharp rises | Successful pumps on the lists |
|---|---|---|---|---|
| 2021-03 | 250 | 7,832 | 12,475 | 16 |
| 2021-06 | 263 | 8,203 | 10,347 | 10 |
| 2021-07 | 264 | 8,574 | 9,042 | 2 |

| Month | Threshold | Alarms | On either list | Unlisted, per 100 coin-days | Successful pumps caught |
|---|---|---|---|---|---|
| 2021-03 | **Model, strict** | 80 | 13 (16%, 9% to 24%) | 0.9 | 11 of 16 |
| 2021-03 | One signal, strict | 55 | 13 (24%, 15% to 33%) | 0.5 | 11 of 16 |
| 2021-06 | **Model, strict** | 82 | 8 (10%, 3% to 18%) | 0.9 | 8 of 10 |
| 2021-06 | One signal, strict | 44 | 6 (14%, 3% to 26%) | 0.5 | 6 of 10 |
| 2021-07 | **Model, strict** | 84 | 1 (1%, 0% to 4%) | 1.0 | 1 of 2 |
| 2021-07 | One signal, strict | 73 | 2 (3%, 0% to 7%) | 0.8 | 1 of 2 |
| 2021-03 | **Model, loose** | 288 | 15 (5%, 3% to 8%) | 3.5 | 13 of 16 |
| 2021-03 | One signal, loose | 122 | 14 (11%, 7% to 17%) | 1.4 | 12 of 16 |
| 2021-06 | **Model, loose** | 362 | 8 (2%, 1% to 4%) | 4.3 | 8 of 10 |
| 2021-06 | One signal, loose | 258 | 9 (3%, 1% to 7%) | 3.0 | 9 of 10 |
| 2021-07 | **Model, loose** | 369 | 2 (1%, 0% to 1%) | 4.3 | 1 of 2 |
| 2021-07 | One signal, loose | 374 | 2 (1%, 0% to 1%) | 4.3 | 1 of 2 |

**Few alarms can be confirmed.** At the strict threshold 22 of 246 match a known announcement: 16% in the busiest month, 10% in the ordinary one and 1% in the quiet one. Two things pull in opposite directions: no list is complete, which hides true alarms, and a month with more pumps always looks better, whatever the detector.

**Over whole months, one signal alone asks for less attention.** At the strict budget it raises 172 alarms against 246, with 21 on a list against 22. The model answers sooner and pays for it with more alarms.

**The clock says the lists miss some.** Groups act on the hour or the half hour. Of the 224 strict alarms of the model on neither list, 95 opened within two minutes of one. At the rate of all the sharp rises of each month, 34 would be expected. The model never sees the clock. Some of them are probably pumps nobody recorded, but this cannot prove which, so all of them count as wrong.

**The shape says nothing.** The plan was to use it as a second hint: a peak within five minutes, and half of the climb given back half an hour later. 68% of the strict alarms have it, and so do 62% of all sharp rises. In these markets most rises end like that, with a group behind them or without one.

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

In each of the 128 pumps that opened a case somebody buys 5 seconds after the start, and every sale takes one second. The result is what $1 became, without fees.

**Most of the time the advice is not to buy.** The strict alarm rings before the purchase in 67 of the 128, and the loose one in 98. Whoever bought all of them anyway got this:

| Sell after | Median | Mean | Lost money | Worst tenth |
|---|---|---|---|---|
| A fall of 10% | 1.01 | 1.06 | 46% | 0.90 |
| 30 seconds | 1.03 | 1.08 | 34% | 0.87 |
| 1 minute | 1.01 | 1.05 | 43% | 0.86 |
| 2 minutes | 1.01 | 1.02 | 45% | 0.82 |
| 15 minutes | 0.92 | 0.92 | 70% | 0.69 |

In the 61 pumps in which the strict alarm had not rung yet:

| Sell after | Median | Mean | Lost money | Worst tenth |
|---|---|---|---|---|
| Detector, strict | 1.03 | 1.04 | 25% | 0.95 |
| A fall of 10% | 1.01 | 1.09 | 39% | 0.92 |
| 30 seconds | 1.03 | 1.08 | 25% | 0.98 |
| 1 minute | 1.02 | 1.10 | 31% | 0.96 |
| 2 minutes | 1.03 | 1.08 | 33% | 0.89 |
| 15 minutes | 0.99 | 0.99 | 54% | 0.78 |

**For whoever did buy, it avoids losses and gives up gains.** Selling at the alarm loses money in 25% of them, against 25% for selling at 30 seconds, and earns 1.04 on average against 1.08, because it leaves while the price is still climbing. With the loose threshold there are only 30 buyers, too few to say much: 20% lose.

## What a few seconds cost

The list of announcements gives minutes, not seconds, and in 30% of the 305 pumps the price had already moved before its minute began. So this table counts from the move itself: the clock starts at the end of the first second in which the price was 3% above normal, the first instant in which anybody could know it. The result is what $1 became fifteen minutes later.

| Bought after | Median | Lost money |
|---|---|---|
| 0 s | 0.984 (0.979 to 0.997) | 57% (52% to 62%) |
| 1 s | 0.978 (0.972 to 0.987) | 62% (57% to 67%) |
| 2 s | 0.973 (0.965 to 0.980) | 65% (60% to 70%) |
| 5 s | 0.961 (0.953 to 0.970) | 68% (62% to 73%) |
| 10 s | 0.960 (0.949 to 0.971) | 70% (66% to 76%) |
| 20 s | 0.952 (0.943 to 0.961) | 75% (70% to 80%) |

**Most of the damage is done before anybody can see it.** Until the third measurement this table started the clock at the beginning of that second, which nobody can know until it ends, and its first row said 35%. `wys late` prints the same table counted from the announced minute. There the losses look smaller, because a purchase "at 5 seconds" is sometimes made before the move.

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

## Against published work

- [Kamps and Kleinberg (2018)](https://doi.org/10.1186/s40163-018-0093-5) were the first: hourly candles, and thresholds on price and volume, with no confirmed pumps to check against.
- [Xu and Livshits (2019)](https://www.usenix.org/conference/usenixsecurity19/presentation/xu-jiahua) predict which coin will be pumped, before it happens. That is another question.
- [La Morgia et al. (2023)](https://doi.org/10.1145/3561300) detect the pump in 25 seconds with signals about rush orders, and publish their list and their features. This project starts from there.

La Morgia et al. classify every 25-second slice of the days around a pump. Their method, run here on their data:

| Split | Pumps | Precision | Recall | F1 | ROC-AUC |
|---|---|---|---|---|---|
| Their five folds, dates mixed | 317 | 0.966 | 0.890 | 0.926 | 0.9999 |
| Oldest 70% to train, newest 30% to test | 95 | 0.967 | 0.916 | 0.941 | 0.9999 |

The paper reports an F1 of 0.945 with five folds, and this rerun stays 0.019 below. The features and the settings of the forest are theirs; the folds and the library version may not be. Their ROC-AUC is almost 1 because nearly every slice is quiet, so it is not comparable with this report.

**False alarms can be compared.** They also left their detector running over the whole history of three coins (table 5 of the paper):

| Whose | Where | Days of one coin | Alarms | Per 100 days |
|---|---|---|---|---|
| La Morgia et al., every alarm | ETH | 1,276 | 24 | 1.9 |
| La Morgia et al., every alarm | ALGO | 591 | 19 | 3.2 |
| La Morgia et al., every alarm | BRD | 1,156 | 17 | 1.5 |
| This model, strict, alarms on neither list | All pairs, 2021-03 | 7,832 | 67 | 0.9 |
| This model, strict, alarms on neither list | All pairs, 2021-06 | 8,203 | 74 | 0.9 |
| This model, strict, alarms on neither list | All pairs, 2021-07 | 8,574 | 83 | 1.0 |

They are of the same size. The rows are not a contest: coins, years and what counts as an alarm are different.

The direct comparison is in the first tables, as "Published signals": their kind of signals and their forest, described at the same nine moments as this model, trained walk-forward on the same development dates and given thresholds for the same budgets. What is new here is that every case is a sharp rise, the split by date with a week in between, and whole months of a whole market with every alarm published.

## What to keep in mind

- **Some questions came after the first look at these dates.** The model, its signals and its thresholds did not change since then. [EVALUATION-ADDENDUM.md](EVALUATION-ADDENDUM.md) and [its sequel](EVALUATION-ADDENDUM-2.md) say which questions, what was already known, and were committed before running the rest.
- An ordinary day is one without a known announcement within a week. Some are probably pumps nobody listed. See [ERRORS.md](ERRORS.md).
- Ardia and Bluteau call an announcement successful when volume jumps. That favours detectors that watch volume, and the single signals most of all.
- One exchange, pairs against bitcoin, 2018 to 2022.
- Trades are historical files. Live, the delay of the connection would be added.
