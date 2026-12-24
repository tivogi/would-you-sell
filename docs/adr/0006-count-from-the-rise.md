# 0006. The five seconds count from the rise, not from the announcement

**Status:** accepted, 2026-12-23. It replaces the starting point of [0002](0002-buy-after-the-announcement.md). The clock of the table was corrected on 2026-12-24

## Context

The player bought five seconds after the announced minute. Two problems appeared:

- The lists give minutes, not seconds, and in 30% of the pumps the price had already moved before its minute began. A purchase "at five seconds" was sometimes made before the move, and sometimes long after it. The table of late buyers looked better than the truth: 49% lost money, against 67% when counted from the first move.
- An ordinary rise has no announcement, so its purchase had to be placed in another way. A careful player could have told the two kinds apart by the first second.

## Decision

Both kinds of round start at the same event: the moment a sharp rise opens a case, found by the same trigger that wakes the detector. The purchase goes in five seconds later. `wys late` prints both ways of counting, and the report explains the difference.

## Alternatives

- **Look for the exact second of each message:** the messages were deleted or never archived.
- **Start at the first move of 3%:** it is what the table of late buyers uses, but a buyer cannot know it in advance, and the trigger already exists.

## Consequences

The game and the detector begin at the same moment, so comparing them is fair. More rounds end in a loss, as they did for real people.

## Corrected afterwards

The table of late buyers started its clock at the *beginning* of the second in which the price crossed 3%. Nobody can know that second before it ends, so its first row belonged to a buyer who saw the future. The clock now starts when that second is over. The row of five seconds hardly moved. The row of the first instant went from 35% losing to more than half.
