# Prompts

One prompt per stage. Each one works in a new Claude Code session opened in this folder. Finish and commit a stage before starting the next.

| Stage | Result | Status |
|---|---|---|
| [01](01-data.md) | Verified trades, bars and causal detector | Done |
| [02](02-rounds.md) | Playable rounds and their contract | Done, later replaced by a rule: [ADR 0007](../docs/adr/0007-rounds-by-rule.md) |
| [03](03-game-core.md) | Web project and game rules, without a finished screen | Done |
| [04](04-screen.md) | The approved screen, playing real rounds | Done |
| [05](05-evaluation.md) | Honest evaluation, and a learned model only if it wins | Done, the model won |
| [06](06-share-and-ship.md) | Share image, accessibility pass, ready to publish | Done, not published |
| [07](07-explain-itself.md) | A page that a stranger understands without sound | Done: [ADR 0009](../docs/adr/0009-explain-while-it-moves.md) |

The prompts are kept as they were written. Where the result differs, the documents explain why: the web follows [DESIGN.md](../docs/DESIGN.md), and the choice of rounds and the second measurement came from the comments of an outside reviewer.
