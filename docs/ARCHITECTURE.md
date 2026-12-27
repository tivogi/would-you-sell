# Architecture

## Goal

Let anyone feel, in under a minute, why a coordinated pump is hard to escape, using real trades. And show a detector that can be trusted because it is tested against the most common mistake in this field: using information from the future.

Out of scope: trading advice, live detection, accounts, a backend.

## Shape

```mermaid
flowchart LR
  lists[Two lists of announcements] --> corpus[corpus.py<br/>which days to study]
  binance[Binance public trades] --> trades[trades.py<br/>download and verify]
  corpus --> dataset[dataset.py<br/>every sharp rise, labelled]
  trades --> signals[signals.py<br/>knows only the past]
  signals --> dataset
  dataset --> learn[learn.py<br/>walk-forward training]
  learn --> frozen[Frozen model<br/>and two thresholds]
  frozen --> second[second.py<br/>failures and advice]
  frozen --> market[market.py<br/>three whole months, every coin]
  signals --> rivals[rivals.py<br/>what the model has to beat]
  rivals --> market
  rivals --> report
  second --> report[(EVALUATION.md)]
  market --> report
  dataset --> choose[choose.py<br/>picks the rounds by rule]
  learn --> choose
  choose --> chosen[(chosen.json)]
  chosen --> rounds[rounds.py<br/>two minutes to play, and what followed]
  trades --> rounds
  report --> rounds
  rounds --> schema{{rounds.schema.json}}
  schema --> json[(rounds.json)]
  json --> game[game.ts<br/>pure reducer]
  game --> screen[Canvas and text]
```

Python runs once, on a developer machine. The site is static: one HTML page, one JSON file, no server and no cost per visit.

## Parts

| Part | Does | Does not |
|---|---|---|
| `events.py` | Parses the list and merges the same pump announced by several groups | Touch the network |
| `trades.py` | Downloads, verifies hashes, caches | Interpret prices |
| `corpus.py` | Joins both lists, picks ordinary days and the date split | Look at prices |
| `bars.py`, `signals.py` | Price every 250 ms, and 40 signals at any second | Know the coin, the date or the future |
| `dataset.py` | One labelled row per sharp rise and moment | Train |
| `learn.py` | Models and walk-forward scores | Touch the newest dates |
| `study.py`, `evaluate.py` | Fit the frozen model and run every measurement in order | Contain metrics |
| `measure.py` | Metrics and intervals, resampling whole days | Choose anything |
| `rivals.py` | Every signal alone and the published signals, with thresholds for the same two budgets | Choose a rival on the newest dates |
| `second.py` | Failed announcements, and the alarm as advice to sell | Change the model or its thresholds |
| `market.py` | Three months of every pair against bitcoin, with the model and its rivals | Decide which months: that was written before, [here](EVALUATION-ADDENDUM.md) and [here](EVALUATION-ADDENDUM-2.md) |
| `published.py` | Reruns the published method on its own data | Touch our cases |
| `report.py`, `prose.py`, `charts.py` | The report, its words and its figures, from `evaluation.json` alone | Measure |
| `detector.py` | The fixed rule, kept as a baseline | Know which coin it is |
| `late.py` | What $1 becomes for buyers 0 to 20 seconds late | Use the detector |
| `alarms.py` | What the detector thinks in each second of a round, when it rings and what it saw then | Use a model that saw that week or later |
| `choose.py` | Picks the rounds by rule | Accept a coin by name |
| `rounds.py` | The climb, the two minutes, what followed, and both results of a round | Read or write files |
| `cli.py` | Wires the parts | Contain rules |

In the browser:

| Part | Does | Does not |
|---|---|---|
| `rounds.ts` | Loads and checks the file | Trust it blindly |
| `game.ts` | The whole game as a pure function of state and time | Know React, the clock or the screen |
| `useGame.ts` | Gives the clock to the game, and keeps the coins already played if the page is reloaded | Contain rules |
| `heat.ts`, `glide.ts` | Money to colour and width, and the spring that moves them | Draw |
| `captions.ts` | Which moments of a round are named, in which order, where each text fits, and the pace of the opening and of the replay | Draw, or know the clock |
| `stage.ts` | Draws the price and its captions on a canvas | Write the texts |
| `words.ts` | Every text, in both languages, with one type | Contain logic |
| `share.ts` | Draws the card with your five results, in the browser | Send it anywhere |

## Data

- **Events.** `SystemsLab-Sapienza/pump-and-dump-dataset` (MIT), pinned by commit and SHA-256. It has 318 distinct Binance announcements after merging duplicates within ten minutes.
- **More events.** 160 successful pumps from Ardia and Bluteau (2024), CC BY 4.0, that are not on the first list. Their failed announcements are used to keep ordinary days clean.
- **Trades.** Daily `aggTrades` files from `data.binance.vision`, each verified against the hash Binance publishes.
- **Three whole months.** Every pair against bitcoin in March, June and July 2021, to see how many alarms are true when nothing is chosen. They are the month with most pumps, an ordinary one and the quietest.
- **Rounds.** Picked by a rule, not by hand. Pumps come from the quarter that moved most, spread from the worst to the best result for somebody who never sells. Ordinary rounds are the strongest rises at the moment of buying. One that starts within five minutes of a round hour or half hour is left out, because that is how groups work. See [ADR 0007](adr/0007-rounds-by-rule.md).

The contract is `contracts/rounds.schema.json`. Prices are relative to what you paid, so every round starts at 1. The moment of the alarm is counted in steps from your purchase, so it is negative when the detector warned first. Each round also carries one score per watched second, known only once that second is over, and `facts` carries the threshold. The page draws the alarm and the scores separately, and two tests, one on each side, check that they agree.

## Rules of the round

1. Your order goes in five seconds after the rise starts. That is a quick person. The start is the moment a case opens, the same for a pump and for an ordinary rise, so the timing gives nothing away. You see those five seconds go by. See [ADR 0006](adr/0006-count-from-the-rise.md).
2. A sale happens one second after the decision, at the average price of that moment. The same delay applies to the detector.
3. You have two minutes. Whoever has not sold by then is paid the price at fifteen minutes, and so is the detector. See [ADR 0008](adr/0008-the-whole-quarter-of-an-hour.md).
4. If the detector rang before you bought, it stays out and keeps its money. If it rings afterwards, it sells. If it never rings, rule 3 applies to it.
5. You see the warning as soon as it rings. The coin and the kind of round stay hidden until the end.

## The detector

It works in two steps.

1. **Trigger.** A case opens when the price breaks the high of the previous ten minutes by 1% with at least five times the usual value traded. It is loose on purpose, between one and three per coin and day.
2. **Model.** For one minute, an ensemble of 400 randomised trees looks at 40 signals: how far and how fast the price rose, value and number of trades against the previous day, purchases that swept several price levels in the same millisecond, and what happened in the hour before. It alerts when the score crosses a threshold fixed during development. There are two thresholds, for one and for five false alarms per 100 days of one coin. The game uses the second, which answers sooner.

It says that a rise looks organised. It does not say when to sell, and it was never trained to.

What is usual for the coin is measured on the day before the case opens and then frozen, so a pump cannot raise its own bar.

The fixed rule it replaced compares five seconds with the previous thirty minutes. It is kept as the baseline. The results are in [EVALUATION.md](EVALUATION.md), and the reasons in [ADR 0005](adr/0005-learned-detector.md).

In the game, each round is judged by a model trained only with cases that ended at least a week earlier. That is why no round is older than the first training step.

## What can go wrong

| Failure | Response |
|---|---|
| A download is cut or altered | The hash fails and nothing is written |
| Binance has no file for that day | The event is left out and counted in the report |
| No trades before the event | `NotPlayable`: there is no way to know what was normal |
| The build is interrupted | The old `rounds.json` stays, because the new one is renamed into place at the end |
| The page cannot load the rounds | The screen says so and offers to try again |

## Security and privacy

No accounts, cookies, analytics or user input beyond clicks. No secrets are needed to build or run it.

## Tests

- **No look-ahead.** Signals are computed again with everything after that second replaced by nonsense. Any difference fails. The same goes for the trigger, the rule and the alarms in the game.
- **The check is checked.** Three deliberate leaks must be caught.
- **Split.** Training always ends more than a week before scoring starts, and never reaches the test.
- **Documents.** The report must match the measured JSON, and the README must quote it.
- **Renaming.** The same trades under another coin name give the same round.
- **Rivals.** The best signal is found when one is planted, and the published signals pass the same check against the future as ours.
- **Contract.** Valid rounds pass and three kinds of broken rounds fail.
- **Downloads.** An altered file is rejected.
- **Choice of rounds.** The same cases give the same rounds, in the same order, whatever order they arrive in.
- **Game.** Selling pays the price one second later, two quick taps do not buy and sell, a key held down does not play alone, a sleeping tab resumes where it was.
- **Captions.** On every published round, no text covers another and no pole crosses one on screens of 390 pixels or more. What is read while something moves is short and has no jargon.
- **Browser.** A whole game adds up to the published prices, the keyboard is enough, a reload keeps the coins already played, the detector can be followed, axe finds nothing wrong in either language, nothing overflows on ten screens or with letters twice as large in either language, and a missing file ends in a way out.

## Known limits

- The trades come from Binance between 2018 and 2022. Other places and years may behave differently.
- The replay assumes your order does not move the price. In thin markets it would, and you would do worse.
- Fees are not included.
- An ordinary round means "no recorded announcement", not proof that nobody organised it.
- The rounds are the ones that moved most, so the game is wilder than an average pump. Each result therefore quotes the share that loses money over all of them.
