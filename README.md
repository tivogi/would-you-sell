# Would you sell?

A real crypto pump replays second by second, at the speed it happened. You put in $100 and choose when to sell. Then you see the peak, what you got, and what a detector that never looks at the future would have done.

![Result of a round: the player sold at $642, the peak was $1,008 and the detector left at $239](docs/img/result.png)

> **Status:** the data pipeline and the design of the main screen are finished. The web version is in progress.

## What the data says

A Telegram group names a coin and thousands of people rush to buy it. How much do a few seconds cost? Measured on 314 announced pumps on Binance between 2018 and 2021:

| Order sent after the announcement | Median result of $1, 15 minutes later | Share that lost money |
|---|---|---|
| 0 seconds | 1.03 | 35% |
| 5 seconds | 1.00 | 49% |
| 20 seconds | 0.97 | 67% |

Reproduce it with `uv run wys late`. Fees and the effect of your own order are not included, and both would make it worse.

## The part I care about

Detectors trained on the past often look great because some feature peeks at the future. Here that is a failing test:

- Every feature is computed twice, with the full series and with the future hidden. The values must be identical.
- Two deliberate leaks are fed to that test, and it must catch them.
- The detector receives prices and volume, never the name of the coin. Renaming a coin changes nothing.

## How it works

```mermaid
flowchart LR
  A[Labelled pump list] --> B[Python pipeline]
  C[Binance public trades] --> B
  B --> D{{JSON contract}}
  D --> E[Static game]
```

Details in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), visual decisions in [docs/DESIGN.md](docs/DESIGN.md), and the reasons behind them in [docs/adr](docs/adr/README.md).

## Run it

You need [uv](https://docs.astral.sh/uv/).

```
cd pipeline
uv sync
uv run pytest
uv run wys build    # downloads what it needs and writes web/public/rounds.json
uv run wys late     # downloads every event day, a few minutes the first time
```

Then open `design/key-screen.html` in a browser.

## Limits

- The trades are from one exchange and from 2018 to 2021.
- The replay assumes your order does not move the price.
- "Ordinary" rounds have no recorded announcement. That is not proof that nobody organised them.
- The detector is a simple rule. A proper evaluation is the next stage.

This is a game about how scams work, not financial advice.

## Credits

Events: [SystemsLab-Sapienza/pump-and-dump-dataset](https://github.com/SystemsLab-Sapienza/pump-and-dump-dataset) (MIT). Trades: [Binance public data](https://data.binance.vision). Motion: [ola](https://github.com/franciscop/ola) (MIT). Type: Anybody and Schibsted Grotesk (OFL).

Built with [Claude Code](https://claude.com/claude-code). The prompts for each stage are in [prompts](prompts/README.md).
