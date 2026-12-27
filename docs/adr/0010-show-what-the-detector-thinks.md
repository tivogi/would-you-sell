# 0010. Show what the detector thinks, second by second

**Status:** accepted, 2026-12-27

## Context

The owner played the version of [ADR 0009](0009-explain-while-it-moves.md) and said that the detector could hardly be noticed: neither what it is for, nor where it detects. The pictures agreed. Its whole presence was a square of nine pixels on the chart and one line of text under a figure four hundred pixels tall. The learned model is the work behind this project, and it looked like a footnote.

The page could not have shown more. The pipeline scored every second of every round and then kept only the second of the alarm.

## Decision

1. **The scores travel to the page** (version 5 of the contract). `chosen.json` and `rounds.json` carry one score for each second that the detector watches, the threshold, and one of its signals at the instant of the alarm: how many times the usual was traded. The rounds, their prices and their alarms did not change.
2. **The detector has a body.** A large square next to your money fills with its suspicion and is stamped "Looks staged" when it warns.
3. **Where it detects is on the chart.** A lane under the price has one bar per second and the line from which it warns. A thick pole joins the caption, the price and the bar that rang.
4. **What it is for is said three times, briefly:** before playing ("it warns you to stay out"), at the end of each coin (when it warned and what it saw, or how far it was from warning), and in the total, with what it did in those five coins.
5. **The opening ends with the detector.** After the scam has gone by, a fourth caption points at the second in which the model flags it.

## Rules it had to keep

- **Nothing from the future.** A bar appears when its second is over, never before. A test compares, for every published round, the first bar over the line with the moment of the alarm.
- **It is a score, not a probability.** The model is trained with balanced classes, so 80 does not mean 80%. The page says "80 of 100" and "How it works" says it is not a probability.
- **It does not say when to sell.** Nothing in the square changes after the alarm, because the model does not know.
- **Mistakes are as visible as successes.** A false alarm stamps the same square, and the result says that the detector was wrong.

## Alternatives

- **A gauge or a needle:** the usual picture for a risk score, and it says nothing about when.
- **The score as a second line over the price:** two scales on one chart. People read crossings that mean nothing.
- **Letting the player cancel the purchase when it warns:** it would show the use of the detector even better, but always obeying gives $100 every time. The game would be about the detector and not about selling in time.

## Consequences

`rounds.json` grows from 100 to 110 KB. The model is still not needed to build the page: its answers are in `chosen.json`.

The player sees the detector change its mind. In some coins the suspicion falls after the alarm. The stamp stays, because an alarm that rang has already been acted on.
