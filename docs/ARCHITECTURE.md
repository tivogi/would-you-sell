# Architecture

## Goal

Let anyone feel, in under a minute, why a coordinated pump is hard to escape, using real trades. And show a detector that can be trusted because it is tested against the most common mistake in this field: using information from the future.

Out of scope: trading advice, live detection, accounts, a backend.

## Shape

```mermaid
flowchart LR
  list[Labelled pump list] --> events[events.py<br/>one event per pump]
  binance[Binance public trades] --> trades[trades.py<br/>download and verify]
  events --> rounds
  trades --> bars[bars.py<br/>price per 250 ms]
  bars --> detector[detector.py<br/>knows only the past]
  detector --> rounds[rounds.py<br/>two playable minutes]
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
| `detector.py` | Robust scores of price rise and volume, and the alert | Know which coin it is |
| `rounds.py` | Purchase time, delays, detector result, choice of ordinary moments | Read or write files |
| `late.py` | Outcome of buying 0 to 20 seconds late, for every pump | Use the detector |
| `cli.py` | Wires the parts and prints a report | Contain rules |

## Data

- **Events.** `SystemsLab-Sapienza/pump-and-dump-dataset` (MIT), pinned by commit and SHA-256. It has 318 distinct Binance announcements after merging duplicates within ten minutes.
- **Trades.** Daily `aggTrades` files from `data.binance.vision`, each verified against the hash Binance publishes.
- **Rounds.** Four are ordinary rises: same kind of coin, no recorded announcement within seven days, and not starting within five minutes of a round half hour. That last rule exists because several strong "ordinary" candidates started seconds away from the hour, which is how pump groups work.

The contract is `contracts/rounds.schema.json`. Prices are relative to what you paid, so every round starts at 1.

## Rules of the round

1. Your order goes in five seconds after the announcement. That is a quick person.
2. A sale happens one second after the decision, at the average price of that moment. The same delay applies to the detector.
3. If the detector raised the alarm in the minute before you bought, it stays out and keeps its money.
4. The coin and the kind of round stay hidden until the end.

## The detector

At each second it compares the rise and the value traded in the last five seconds with the previous thirty minutes, using median and median deviation, and leaves a five-second gap so a move cannot hide inside its own baseline. It alerts when both scores exceed 8 and the rise exceeds 3%.

It is a baseline. A learned model replaces it only if it wins on later dates it has never seen (`prompts/05-evaluation.md`).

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

- **No look-ahead.** Features are computed on the full series and on the series cut at many points. Any difference fails.
- **The check is checked.** Two deliberate leaks, a centred window and a scale taken from the whole day, must be caught.
- **Renaming.** The same trades under another coin name give the same round.
- **Contract.** Valid rounds pass and three kinds of broken rounds fail.
- **Downloads.** An altered file is rejected.

## Known limits

- The trades come from Binance between 2018 and 2021. Other places and years may behave differently.
- The replay assumes your order does not move the price. In thin markets it would, and you would do worse.
- Fees are not included.
- An ordinary round means "no recorded announcement", not proof that nobody organised it.
- The ten rounds were picked to show different endings. They are not a sample; `wys late` covers all events.
