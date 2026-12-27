# What is not mine

The code, the texts and the design of this repository are under the [LICENSE](LICENSE). This page lists what comes from others, each with its own licence.

| What | From | Licence |
|---|---|---|
| Dates and coins of announced pumps | [pump-and-dump-dataset](https://github.com/SystemsLab-Sapienza/pump-and-dump-dataset), SystemsLab, Sapienza University of Rome | MIT |
| More announcements | Ardia and Bluteau, [data](https://doi.org/10.5281/zenodo.12019080) of [Twitter and cryptocurrency pump-and-dumps](https://doi.org/10.1016/j.irfa.2024.103479) | CC BY 4.0 |
| Trades | [Binance Vision](https://data.binance.vision), under its [dataset terms](https://github.com/binance/binance-public-data/blob/master/TERMS_AND_CONDITIONS.md) | CC BY-NC-SA 4.0 |
| Type | Anybody and Schibsted Grotesk | OFL 1.1 |
| Page | React | MIT |
| First sketch, in `design/vendor` | [ola](https://github.com/franciscop/ola) | MIT |
| Guidance for agents, in `.claude/skills` | [ECC](https://github.com/affaan-m/ECC), by Affaan Mustafa | MIT, in `.claude/ECC-LICENSE` |

**What comes from the trades of Binance Vision keeps its licence, [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/), and not the one of this repository.** That is `web/public/rounds.json`, `pipeline/chosen.json`, `docs/evaluation.json`, the figures of `docs/EVALUATION*.md` and `docs/ERRORS.md`, and the pictures and videos that show those prices. They were changed: trades were joined into prices every quarter of a second, scaled to an entry of $100, and measured. Binance does not sponsor or endorse this project.

Building the page writes `licenses.txt` next to it, with the full licence of each library and typeface that it carries. The libraries of Python are not included: `uv` downloads them, each with its licence.
