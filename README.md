# Would you sell in time?

A coin shoots up and you put in $100. It really happened, second by second, at this speed. It may be a scam run from Telegram or a rise like any other. You choose when to sell, against a detector that cannot see the future either.

![A real pump from December 2020: $100 becomes $452 in 75 seconds, the player sells, and the price falls without them](docs/img/round.gif)

*The climb is sped up here. In the game it lasts what it lasted.*

## Three findings

**Five seconds are enough to be late.** Whoever buys five seconds after the rise begins has lost money a quarter of an hour later in 67% of 305 announced pumps. At second zero it is 35%.

**A learned detector catches 80% of the pumps with 1.4 false alarms per 100 days of one coin.** The best single number, how much is being traded against the usual, catches 63% with 3.1. Both were measured on dates that built nothing.

**In a whole month of the whole market, 13 of its 80 alarms match a known announcement.** Almost half of the others rang near a round hour or half hour, when groups act and three times what chance would give. Some are probably pumps nobody wrote down. They still count as wrong.

![Pumps caught by false alarms allowed, for the model, the single number and the first rule](docs/img/trade-off.svg)

|  | Pumps caught | False alarms per 100 coin-days | ROC-AUC | PR-AUC |
|---|---|---|---|---|
| **Model** | 80% (74% to 87%) | 1.4 (0.6 to 2.3) | 0.967 (0.943 to 0.985) | 0.852 |
| One number | 63% (56% to 72%) | 3.1 (1.9 to 4.4) | 0.961 (0.935 to 0.980) | 0.785 |
| Fixed rule | 76% (68% to 82%) | 23.8 (19.4 to 28.6) | 0.858 (0.815 to 0.902) | 0.677 |

Pumps of 5% or more, October 2020 to April 2022, with 95% intervals. ROC-AUC looks excellent for everybody here, even for one number, so it is the last thing to look at. The [full report](docs/EVALUATION.md) also has what the alarm is worth as advice, the announcements that failed, and [five mistakes](docs/ERRORS.md) looked at one by one.

## How it avoids fooling itself

| Way to look better than you are | What stops it |
|---|---|
| A signal peeks at the future | Every signal is recomputed with the future replaced by nonsense. If a value changes, the test fails. Three deliberate leaks must be caught too |
| Seconds of the same pump on both sides of the split | Split by date, with a week dropped in between |
| Trying things until the test looks good | The rules were [committed](docs/adr/0005-learned-detector.md) before opening the test, and so were the [later questions](docs/EVALUATION-ADDENDUM.md) |
| Easy cases | Quiet seconds are left out: every case is a sharp rise |
| No simple rival | One number, a fixed rule and the published kind of signals run on the same cases |
| Rounds that flatter the detector | A [rule](docs/adr/0007-rounds-by-rule.md) picks them, and it never looks at what the detector did |

## What is new here

[La Morgia et al.](https://doi.org/10.1145/3561300) published one of the two lists used here, and a detector for it. This project reruns their method (F1 0.926, against the 0.945 of the paper), then asks a harder question. Theirs separates a pump from every other moment, and most moments are quiet. This one separates it from other sharp rises, in seconds, on later dates, and then on a month of 250 coins with nothing left out. And it lets you feel the answer with your own thumb.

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

Python runs once. The page is 80 KB of compressed code and 73 KB of prices, with no server, no cookies and no requests to anybody else. More in [architecture](docs/ARCHITECTURE.md), [design](docs/DESIGN.md) and [decisions](docs/adr/README.md).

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

The full evaluation downloads about 14,000 small files, 2.3 GB, the first time. After that it takes five minutes on six cores, without a graphics card.

In `web`, `npm test` checks the rules of the game and `npm run e2e` plays a whole game in a real browser.

## Limits

- One exchange, pairs against bitcoin, 2018 to 2022.
- The replay assumes your order does not move the price and charges no fees. Real life would be worse.
- An ordinary rise is one without a recorded announcement. That does not prove nobody organised it.
- The detector was measured on historical files. Live, the delay of the connection would be added.
- As advice to sell, the alarm avoids losses and gives up gains: it often rings before you have even bought.

This is a game about how a scam works, not financial advice.

## Credits

Announcements: [SystemsLab-Sapienza/pump-and-dump-dataset](https://github.com/SystemsLab-Sapienza/pump-and-dump-dataset) (MIT) and Ardia and Bluteau, [Twitter and cryptocurrency pump-and-dumps](https://doi.org/10.1016/j.irfa.2024.103479), 2024, [data](https://doi.org/10.5281/zenodo.12019080) (CC BY 4.0). Trades: [Binance public data](https://data.binance.vision). Type: Anybody and Schibsted Grotesk (OFL).

Built with [Claude Code](https://claude.com/claude-code). The prompt of each stage is in [prompts](prompts/README.md).
