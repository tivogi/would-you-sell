# Architecture

## Goal

Let anyone feel, in under a minute, why a coordinated pump is hard to escape, using real trades. And show a detector that can be trusted because it is tested against the most common mistake in this field: using information from the future.

Out of scope: trading advice, live detection, accounts, a backend.

## Shape

```mermaid
flowchart LR
  list[Labelled pump list] --> events[events.py<br/>one event per pump]
  binance[Binance public trades] --> trades[trades.py<br/>download and verify]
  more[Second list, Ardia and Bluteau] --> corpus[corpus.py<br/>which days to study]
  events --> corpus
  events --> rounds
  trades --> bars[bars.py<br/>price per 250 ms]
  trades --> signals[signals.py<br/>knows only the past]
  corpus --> dataset[dataset.py<br/>labelled openings]
  signals --> dataset
  dataset --> learn[learn.py<br/>walk-forward training]
  learn --> report[(EVALUATION.md)]
  learn --> alarms[(alarms.json)]
  alarms --> rounds[rounds.py<br/>two playable minutes]
  bars --> rounds
  rounds --> schema{{rounds.schema.json}}
  schema --> json[(rounds.json)]
  json --> game[Game state<br/>pure reducer]
  game --> screen[Canvas and text]
```

Python runs once, on a developer machine. The site is static: one HTML page, one JSON file, no server and no cost per visit.

## Parts

| Part | Does | Does not |
|---|---|---|
| `events.py` | Parses the list and merges the same pump announced by several groups | Touch the network |
| `trades.py` | Downloads, verifies hashes, caches | Interpret prices |
| `bars.py` | Volume-weighted price and value per step | Look beyond the step |
| `corpus.py` | Joins both lists, picks ordinary days and the date split | Look at prices |
| `signals.py` | Marks sharp rises and measures 40 signals at any second | Know the coin, the date or the future |
| `dataset.py` | One labelled row per sharp rise and moment | Train |
| `learn.py` | Models and walk-forward scores | Touch the newest dates |
| `measure.py`, `report.py` | Metrics, intervals, false alarms, and the report | Choose anything |
| `alarms.py` | When the detector alerts in each round | Use a model that saw that week or later |
| `detector.py` | The fixed rule, kept as the baseline to beat | Know which coin it is |
| `rounds.py` | Purchase time, delays, detector result, choice of ordinary moments | Read or write files |
| `late.py` | Outcome of buying 0 to 20 seconds late, for every pump | Use the detector |
| `cli.py` | Wires the parts and prints a report | Contain rules |

## Data

- **Events.** `SystemsLab-Sapienza/pump-and-dump-dataset` (MIT), pinned by commit and SHA-256. It has 318 distinct Binance announcements after merging duplicates within ten minutes.
- **More events.** 160 successful pumps from Ardia and Bluteau (2024), CC BY 4.0, that are not on the first list. Their failed announcements are used to keep ordinary days clean.
- **Trades.** Daily `aggTrades` files from `data.binance.vision`, each verified against the hash Binance publishes.
- **Rounds.** Four are ordinary rises: same kind of coin, no recorded announcement within seven days, and not starting within five minutes of a round half hour. That last rule exists because several strong "ordinary" candidates started seconds away from the hour, which is how pump groups work.

The contract is `contracts/rounds.schema.json`. Prices are relative to what you paid, so every round starts at 1.

## Rules of the round

1. Your order goes in five seconds after the announcement. That is a quick person.
2. A sale happens one second after the decision, at the average price of that moment. The same delay applies to the detector.
3. If the detector raised the alarm in the minute before you bought, it stays out and keeps its money.
4. The coin and the kind of round stay hidden until the end.

## The detector

It works in two steps.

1. **Trigger.** A case opens when the price breaks the high of the previous ten minutes by 1% with at least five times the usual value traded. It is loose on purpose, between one and three per coin and day.
2. **Model.** For one minute, an ensemble of 400 randomised trees looks at 40 signals: how far and how fast the price rose, value and number of trades against the previous day, purchases that swept several price levels in the same millisecond, and what happened in the hour before. It alerts when the score crosses a threshold fixed during development.

What is usual for the coin is measured on the day before the case opens and then frozen, so a pump cannot raise its own bar.

The fixed rule it replaced compares five seconds with the previous thirty minutes. It is kept as the baseline. The results are in [EVALUATION.md](EVALUATION.md), and the reasons in [ADR 0005](adr/0005-learned-detector.md).

In the game, each round is judged by a model trained only with pumps that ended at least a week earlier. For the oldest round that means four pumps, so that model is weak.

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
- **Contract.** Valid rounds pass and three kinds of broken rounds fail.
- **Downloads.** An altered file is rejected.

## Known limits

- The trades come from Binance between 2018 and 2022. Other places and years may behave differently.
- The replay assumes your order does not move the price. In thin markets it would, and you would do worse.
- Fees are not included.
- An ordinary round means "no recorded announcement", not proof that nobody organised it.
- The ten rounds were picked to show different endings. They are not a sample; `wys late` covers all events.
