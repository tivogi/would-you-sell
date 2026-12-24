# 0007. The rounds are picked by a rule

**Status:** accepted, 2026-12-23. The rule was corrected on 2026-12-24

## Context

The first ten rounds were chosen by hand to show different endings. That invites the obvious question: were they the ones where the detector looks good? It also gave every ordinary round a similar, smaller size, which gave the answer away.

The first rule had a flaw of its own, found by an outside reviewer. It took the ordinary rises that went highest *after* the purchase. Holding them always paid, so the game taught patience by selection.

## Decision

`wys choose` picks twenty rounds, four games of five, three pumps and two ordinary rises in each.

1. Only cases the detector can judge without having seen that week, and with at least 300 trades in the two minutes, because fewer look like a frozen screen.
2. Both kinds come from the quarter of their kind with the widest swing, up or down.
3. Pumps: eleven spread evenly from the worst to the best result for somebody who never sells, plus the second wildest one.
4. Ordinary rises: the eight that had climbed most *by the moment of buying*, one per coin, not starting near a round hour or half hour. What they did later plays no part.
5. The wildest pump plays behind the title and is not a round.

The first game opens with the bad pump that climbs most, so that there is something to decide, and closes with the second wildest. In the others the order is shuffled with a fixed seed. The rule never looks at what the detector did.

## Alternatives

- **Random rounds:** honest, and most are two minutes in which little happens.
- **By hand, with a disclaimer:** nobody could check it.
- **Ordinary rises by how high they went:** the flaw above.

## Consequences

The game is wilder than an average pump, and says so: every result quotes the share that loses money over all of them. The detector often stays out or leaves early, because that is what it does. `wys build` prints what never selling and the detector make in each game, so a rule that favours one of them is seen at once.
