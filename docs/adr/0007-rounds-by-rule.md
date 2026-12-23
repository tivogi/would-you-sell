# 0007. The rounds are picked by a rule

**Status:** accepted, 2026-12-23

## Context

The first ten rounds were chosen by hand to show different endings. That invites the obvious question: were they the ones where the detector looks good? It also gave every ordinary round a similar, smaller size, which gave the answer away.

## Decision

`wys choose` picks twenty rounds, four games of five, three pumps and two ordinary rises in each.

1. Only cases the detector can judge without having seen that week, and with at least 300 trades in the two minutes, because fewer look like a frozen screen.
2. Pumps: from the quarter with the widest swing, eleven spread evenly from the worst to the best result after two minutes, plus the wildest one.
3. Ordinary rises: the strongest eight, one per coin, not starting near a round hour or half hour.
4. The second wildest pump plays behind the title and is not a round.

The first game opens with a losing pump and closes with the wildest. In the others the order is shuffled with a fixed seed. The rule never looks at what the detector did.

## Alternatives

- **Random rounds:** honest, and most are two minutes in which little happens.
- **By hand, with a disclaimer:** nobody could check it.

## Consequences

The game is wilder than an average pump, and says so: every result quotes the share that loses money over all of them. The detector often stays out or leaves early, because that is what it does.
