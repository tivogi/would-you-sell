# 0002. The player buys five seconds after the announcement

**Status:** the five seconds stand. What they are counted from was changed by [0006](0006-count-from-the-rise.md), 2026-12-23

## Context

The first version put the money in before the announcement. The replay then rewarded almost any choice, because the player had the position of an organiser, not of a member. That tells the opposite of what happens to most people.

`wys late` measures the difference on every event: the later the order, the lower the median result and the larger the share of people who lose.

## Decision

The order goes in five seconds after the message: read it, type the coin, confirm. Selling takes one more second. The detector has the same delay.

## Alternatives

- **Buy at second zero:** dramatic and false.
- **Let the player choose when to buy:** two decisions blur the one the game is about.
- **A random delay:** harder to explain, and results could not be compared.

## Consequences

Some rounds end below what was paid, as they did for real people. The start of each round is quieter than a dramatised version would be.
