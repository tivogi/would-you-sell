# 0009. The page explains itself while it moves

**Status:** accepted, 2026-12-25

## Context

The owner of the project played it and thought the detector told you when to sell. It does not: it says whether a rise looks organised. Somebody watching a video of the game would have understood even less. Three things caused it:

- The first page explained everything in three paragraphs, before anything had happened.
- The detector appeared as one sentence, "saw this coming and stayed out". It did not say when it had warned, nor why its $100 never moved.
- The chart had marks without names. What a pump and dump is came at the very end, in the total.

## Decision

1. **Show it first.** Behind the title a real scam goes by in nine seconds, with three captions on the line itself: they agree, it jumps, they sell. What there is to do comes afterwards. Any touch skips it.
2. **Name every moment where it happens.** The start of the rise, the warning, your purchase, your sale, the highest point and the fifteen minutes each have a caption and a pole down to the line.
3. **The detector is a rival you can see.** Its money and what it is doing have a fixed place during the whole round.
4. **The result replays the round** and stops at every caption. Its title is one sentence on what the coin was and one on who won and why. False alarms and missed scams are said there too.
5. **The moment of the alarm joins the contract** (version 4). It was already in `chosen.json`, but the page only knew that the detector had stayed out. The rounds, their prices and what the detector did are the same as before.

What moves is read in passing, so those texts have at most thirteen words and no jargon. A test checks it. The name "pump and dump" appears once, at the end, after having seen one.

## Alternatives

- **A tutorial before the game:** one more thing to read, and people skip it.
- **A legend for the marks:** the eye has to travel between the legend and the line while the line moves.
- **Captions as page elements over the canvas:** they could be selected and enlarged, but every frame would move them in the layout. The canvas draws them, and the same facts are in the text of the page for whoever listens.

## Consequences

The caption logic is a pure module, `web/src/captions.ts`, tested over every published round: no text covers another. On very low screens the oldest captions leave so that the line keeps its height.

The player now learns that the detector has warned before deciding. That is the honest version of the rivalry: the warning is what the detector offers, and it is sometimes wrong.
