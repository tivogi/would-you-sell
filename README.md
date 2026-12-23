# Would you sell?

A real crypto pump replays second by second, at the speed it happened. You put in $100 and choose when to sell. Then you see the peak, what you got, and what a detector that never looks at the future would have done.

![Result of a round: the player sold at $642, the peak was $1,008 and the detector left at $239](docs/img/result.png)

> **Status:** the data, the detector, its evaluation and the design of the main screen are finished. The web version is in progress.

## What the data says

A Telegram group names a coin and thousands of people rush to buy it. How much do a few seconds cost? Measured on 314 announced pumps on Binance between 2018 and 2021:

| Order sent after the announcement | Median result of $1, 15 minutes later | Share that lost money |
|---|---|---|
| 0 seconds | 1.03 | 35% |
| 5 seconds | 1.00 | 49% |
| 20 seconds | 0.97 | 67% |

Reproduce it with `uv run wys late`. Fees and the effect of your own order are not included, and both would make it worse.

## How good is the detector?

**ROC-AUC 0.967** (95% interval 0.943 to 0.985) at telling a coordinated pump from an ordinary sharp rise, 15 seconds after it starts. It was measured once, on 128 pumps and 2,134 ordinary rises from dates it had never seen. A fixed rule scores 0.858 on the same cases.

![Pumps caught by false alarms allowed: the learned model stays well above the fixed rule](docs/img/trade-off.svg)

At one false alarm every 70 days of a coin, it catches 80% of the pumps that moved the price by 5% or more, usually within 3 seconds. The full report, with its mistakes, is in [docs/EVALUATION.md](docs/EVALUATION.md) and [docs/ERRORS.md](docs/ERRORS.md).

## The part I care about

Detectors trained on the past often look great for the wrong reasons. Here each one has a check:

| Way to fool yourself | What stops it |
|---|---|
| A signal peeks at the future | Every signal is recomputed with the future replaced by nonsense. If a value changes, the test fails. A deliberate leak must be caught too |
| Random split: seconds of the same pump on both sides | Split by date, with a week dropped in between |
| Trying things until the test looks good | The rules were [written and committed](docs/adr/0005-learned-detector.md) before the test was opened |
| Easy cases inflate the score | Quiet seconds are left out. Every case is a sharp rise |
| Learning which coins or days are suspicious | It never sees the name, and in the calm hours of pump days it is wrong in 2 of 301 rises |

## How it works

```mermaid
flowchart LR
  A[Two lists of announced pumps] --> B[Python pipeline]
  C[Binance public trades] --> B
  B --> M[Learned detector]
  M --> E2[Evaluation report]
  M --> D{{JSON contract}}
  D --> E[Static game]
```

Details in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), visual decisions in [docs/DESIGN.md](docs/DESIGN.md), and the reasons behind them in [docs/adr](docs/adr/README.md).

## Run it

You need [uv](https://docs.astral.sh/uv/).

```
cd pipeline
uv sync --group model
uv run pytest
uv run wys build    # downloads what it needs and writes web/public/rounds.json
uv run wys late     # downloads every event day, a few minutes the first time
uv run --group model wys evaluate              # compares models on development dates
uv run --group model wys evaluate --open-test  # also writes docs/EVALUATION.md
```

The evaluation downloads 6,238 small files (411 MB) the first time and then takes about three minutes on six cores. No graphics card is needed.

Then open `design/key-screen.html` in a browser.

## Limits

- The trades are from one exchange and from 2018 to 2022.
- The replay assumes your order does not move the price.
- "Ordinary" rounds have no recorded announcement. That is not proof that nobody organised them.
- The detector was measured on historical files. Live, the delay of the connection would be added.

This is a game about how scams work, not financial advice.

## Credits

Events: [SystemsLab-Sapienza/pump-and-dump-dataset](https://github.com/SystemsLab-Sapienza/pump-and-dump-dataset) (MIT) and Ardia and Bluteau (2024), [Twitter and cryptocurrency pump-and-dumps](https://doi.org/10.1016/j.irfa.2024.103479), data at [doi.org/10.5281/zenodo.12019080](https://doi.org/10.5281/zenodo.12019080) (CC BY 4.0). Trades: [Binance public data](https://data.binance.vision). Motion: [ola](https://github.com/franciscop/ola) (MIT). Type: Anybody and Schibsted Grotesk (OFL).

Built with [Claude Code](https://claude.com/claude-code). The prompts for each stage are in [prompts](prompts/README.md).
