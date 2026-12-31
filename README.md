# Would you sell in time?

A group agrees on Telegram to buy the same coin at once. The price jumps, the organisers sell to whoever arrives late, and it falls. That scam is called a pump and dump, and this game replays real ones at the speed they had.

You are the one who arrives late, with $100, and you choose when to sell. Your rival is a detector that warns when a rise looks staged. Some of the coins rose on their own.

**[Play it](https://tivogi.github.io/would-you-sell/)** in your browser. There is nothing to install.

![A visit to the game: a scam explained on its own line, a real case from August 2021 played by somebody who sells in time, and the same case replayed with every moment named](docs/img/round.gif)

*NAS, 22 August 2021, at the speed it had. The detector warned one second after the rise began, and its square was stamped. The player bought five seconds late and sold in time.*

The whole story, 38 seconds with sound.

https://github.com/user-attachments/assets/76b827b1-7c03-4a71-b8b2-bc89757785ea

## What the detector does

It answers one question: **does this rise look staged?** When a coin shoots up, it watches it every second for one minute, comparing the price, the purchases and the number of trades with the day before. It does not know the name of the coin, the date or what comes next. If the rise looks enough like the scams it studied, it warns.

| While you play | When it ends |
|---|---|
| ![The price of your coins, very large, over a pink background. The square of the detector says "Looks staged"](docs/img/play.png) | ![The round explained: you have $67, the detector kept its $100, and the line of the price names each moment](docs/img/result.png) |

You can watch it think. A square next to your money fills with its suspicion and is stamped "Looks staged" when it warns. Under the price, one bar per second shows the same score against the line from which it warns, so you see where it detected the scam, when, and how sure it was. The score goes from 0 to 100 and is not a probability.

It does not predict the top, nor the best moment to sell. Its money in the game follows from the warning:

| The warning comes | The detector | What it has at the end |
|---|---|---|
| Before your purchase goes through | Does not buy | Its $100 |
| After you both bought | Sells, and its order takes one second, like yours | The price of that second |
| Never | Keeps the coin | The price after fifteen minutes |

It is sometimes wrong. A false alarm keeps it out of a rise that was fine, and the game says so.

## Three findings

**Five seconds are enough to be late.** Whoever buys five seconds after the rise can be seen has lost money a quarter of an hour later in 68% of 305 announced pumps. Even at the first instant anybody could know, it is 57%.

**A learned detector buys time, not accuracy.** It catches 80% of the pumps with 1.4 false alarms per 100 days of one coin. The best single signal, traded value against the busiest minute of the day before, comes close: 73% with 1.9. But it needs a median of 11 seconds, and the model needs 3.

**In three whole months of the whole market, 22 of its 246 alarms match a known announcement.** That is 16% in the month with most pumps and 1% in the one with fewest. The single signal does as well with fewer alarms: 21 of 172. Of the model's alarms on no list, 95 of 224 rang near a round hour or half hour, when groups act, and chance would give 34. Some are probably pumps nobody wrote down. They still count as wrong.

![Pumps caught by false alarms allowed, for the model and its rivals](docs/img/trade-off.svg)

|  | Pumps caught | False alarms per 100 coin-days | Known within 5 s | Median wait |
|---|---|---|---|---|
| **Model** | 80% (74% to 87%) | 1.4 (0.6 to 2.3) | 51% | 3 s |
| One signal | 73% (65% to 80%) | 1.9 (1.0 to 2.9) | 24% | 11 s |
| Published signals | 69% (61% to 77%) | 1.3 (0.6 to 2.1) | 21% | 6 s |
| Fixed rule | 76% (68% to 82%) | 23.8 (19.4 to 28.6) | 69% | 1 s |

Pumps of 5% or more, October 2020 to April 2022, dates that built nothing, with 95% intervals. The published signals are those of [La Morgia et al.](https://doi.org/10.1145/3561300), trained and judged with the same tools. **Tell them the time of day and they are as good as the model**, because groups like round hours: 82% with 1.1, against 83% with 1.7.

The rival in the game uses the same model with a looser alarm, because there a second matters more than a false alarm: 88% with 5.5, half of them within 1 s.

The ROC-AUC of the model is 0.967 (0.943 to 0.985). It says little here, since the single signal has 0.959. The [full report](docs/EVALUATION.md) also has what the alarm is worth as advice, the announcements that failed, and [five mistakes](docs/ERRORS.md) looked at one by one.

## How it avoids fooling itself

| Way to look better than you are | What stops it |
|---|---|
| A signal peeks at the future | Every signal is recomputed with the future replaced by nonsense. If a value changes, the test fails. Three deliberate leaks must be caught too |
| Seconds of the same pump on both sides of the split | Split by date, with a week dropped in between |
| Trying things until the test looks good | The rules were [committed](docs/adr/0005-learned-detector.md) before opening the test, and so were the [later](docs/EVALUATION-ADDENDUM.md) [questions](docs/EVALUATION-ADDENDUM-2.md) |
| Easy cases | Quiet seconds are left out: every case is a sharp rise |
| No fair rival | Every signal is tried alone, and the best one of the development dates runs next to the model. So do a fixed rule and the published signals |
| Rounds that flatter the detector | A [rule](docs/adr/0007-rounds-by-rule.md) picks them, and it never looks at what the detector did. If you never sell, you are paid [a quarter of an hour later](docs/adr/0008-the-whole-quarter-of-an-hour.md) |

## What is new here

[La Morgia et al.](https://doi.org/10.1145/3561300) published one of the two lists used here, and a detector for it. This project reruns their method (F1 0.926, against the 0.945 of the paper), then asks a harder question. Theirs separates a pump from every other moment, and most moments are quiet. This one separates it from other sharp rises, in seconds, on later dates, and then on three months of about 250 coins with nothing left out. And it lets you feel the answer with your own thumb.

## How it works

```mermaid
flowchart LR
  A[Two public lists of announcements] --> B[Python pipeline]
  C[Binance public trades] --> B
  B --> M[Detector]
  M --> R[Evaluation report]
  M --> D{{JSON contract}}
  D --> E[Static game]
```

Python runs once. The page is 86 KB of compressed code and 24 KB of compressed prices, with no server, no cookies and no requests to anybody else. More in [architecture](docs/ARCHITECTURE.md), [design](docs/DESIGN.md) and [decisions](docs/adr/README.md).

## Run it

Play, with [Node](https://nodejs.org) 22.18 or later:

```
cd web
npm ci
npm run dev
```

Check, with [uv](https://docs.astral.sh/uv/):

```
cd pipeline
uv sync --group model
uv run pytest
uv run wys build     # downloads what the rounds need and writes web/public/rounds.json
uv run wys late      # what a few seconds cost, counted from the announced minute
uv run --group model wys evaluate --open-test   # writes docs/EVALUATION.md
uv run --group model wys choose                 # picks the rounds
```

The full evaluation downloads about 32,000 small files the first time, one per coin and day. After that it takes about twenty minutes on six cores, without a graphics card.

In `web`, `npm test` checks the rules of the game and the captions of every round, and `npm run e2e` plays a whole game in a real browser, in both languages, with [axe](https://github.com/dequelabs/axe-core) looking at every state.

## Limits

- One exchange, pairs against bitcoin, 2018 to 2022.
- The replay assumes your order does not move the price and charges no fees. Real life would be worse.
- An ordinary rise is one without a recorded announcement. That does not prove nobody organised it.
- The detector was measured on historical files. Live, the delay of the connection would be added.
- As advice to sell, the alarm avoids losses and gives up gains: it often rings before you have even bought.

This is a game about how a scam works, not financial advice.

## Credits

Announcements: [SystemsLab-Sapienza/pump-and-dump-dataset](https://github.com/SystemsLab-Sapienza/pump-and-dump-dataset) (MIT) and Ardia and Bluteau, [Twitter and cryptocurrency pump-and-dumps](https://doi.org/10.1016/j.irfa.2024.103479), 2024, [data](https://doi.org/10.5281/zenodo.12019080) (CC BY 4.0). Trades: [Binance public data](https://data.binance.vision). Type: Anybody and Schibsted Grotesk (OFL).

## How it was built

With [Claude Code](https://claude.com/claude-code), one stage at a time. Every agent reads the same [instructions](AGENTS.md), each stage has its [prompt](prompts/README.md), and each decision is [written down](docs/adr/README.md) with what was discarded. One command, `node check.mjs`, runs every check here and in CI. The files with results are [closed](.claude/settings.json) to edits by hand, and [a reviewer](.claude/agents/reviewer.md) that did not write the change looks for the mistakes this project is prone to.

The history was rewritten once, just before it was published, to change the author's address and the licence file. Dates, code and messages are the originals, and the commit numbers that the documents quote were updated.

## License

Copyright © 2026 Tomás Vicente. You may read and run this code for noncommercial purposes. Changing it, copying it into another project or distributing it needs my written permission: [PolyForm Strict 1.0.0](LICENSE). The source is public, but this is not open source.

What comes from others keeps its own licence: [NOTICE.md](NOTICE.md).
