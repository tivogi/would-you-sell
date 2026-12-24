# 0008. Whoever does not sell is paid at fifteen minutes

**Status:** accepted, 2026-12-24

## Context

A round lasts two minutes, and whoever had not sold was paid the price of the last second. Two reviewers, one from the field and one from design, arrived at the same problem from opposite sides: in most rounds holding was the best choice, while the text under the result said that most people who hold lose money. The text was right. The loss comes later, when the group has finished selling, and the round ended before it.

## Decision

1. You still have two minutes to sell, at the speed they had.
2. If you do not, you are paid the price at fifteen minutes, the same moment the table of late buyers uses. The detector is treated the same way.
3. The result shows the two minutes and, narrower, the thirteen that follow.
4. The total compares three people: you, the detector, and whoever never sells.
5. The five seconds before your purchase are shown too, after ten calm ones. The price you see is not the price you will pay, and that is how it feels.

## Alternatives

- **Rounds of fifteen minutes:** nobody would wait, and speeding them up would hide the second it takes to sell.
- **Only pumps that fall within two minutes:** it would hide that many do not.

## Consequences

Never selling loses in some games and wins in others, as it did. The data file grows by 78 prices per round.
