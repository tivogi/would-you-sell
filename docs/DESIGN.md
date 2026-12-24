# Design

**Idea: greed has a temperature.** The whole screen is the thermometer. No black terminal, no neon, no candles.

## What people should feel

Calm, then warmth, then the pull of one more second. The interface never says "up is good".

## Signature

The amount of money is the picture. As it rises, the figure gets **wider**, not just larger in value, until it nearly touches the edge of the screen. When it falls, it narrows. The height never changes, so the width reads as pressure. The title does the same on arrival, driven by a real pump.

## Tokens

`design/tokens.css` holds them. Contrast was measured on the page.

| Name | Value | Meaning |
|---|---|---|
| Ice | `#DCE7EA` | Nothing is happening |
| Euphoria | `#FF6F91` | It is rising |
| Greed | `#FFB21A` | It has more than doubled |
| Ash | `#A9B4BA` | It is over |
| Ink | `#1F2A44` | All text and the button |

The screen is pink at $130 and yellow from $220, so the usual pump also has a colour, and not only the wildest.

**Type.** Anybody for the figure and the button, because its width axis runs from 50 to 150. Schibsted Grotesk for the rest.

## Layout

One figure, one shape, one button. The button runs along the bottom of the screen so that nobody has to aim. The right edge of the shape is now: to its right nothing is painted because nothing has happened.

The header is part of the page, not laid over it, so nothing can ever be printed under it. Sizes change in `em`: larger letters bring the narrow layout instead of breaking the wide one.

The dotted line is what you paid, always marked `$100`. Before it, paler, is the climb you did not own. Three marks tell who sold where, by shape and not by colour: a circle for you, a square for the detector, a triangle for the peak. The hollow circle is where you pressed, and the solid one is where you were paid.

## The second that hurts

A sale takes one second, and that second is the most honest part of the game. The price you pressed at stays on screen, the figure keeps moving, and then the words say both numbers: "You pressed at $133 and got $144", or $338 and $99. After that the chart goes on without you, ten times faster, with a second figure next to yours: what you would have if you had waited.

The result gives the two minutes 70% of the width and the thirteen that follow the rest, with a line between them. What was never yours is paler.

## Motion

| What moves | Why | How |
|---|---|---|
| Width of the figure | Shows the size of the gain | A spring without bounce, about 260 ms, that can change target at any time |
| Colour of the screen | Shows how far from calm you are | The same spring and the same clock |
| The title on arrival | Teaches that letters can stretch with the price | It follows the opening pump, once |

The spring is `web/src/glide.ts`, a few lines of our own. The first version used a small library, `ola`, which breaks if the clock of the browser goes back. A critically damped spring has an exact formula, so it gives the same answer at 30 or 144 frames per second.

**Reduced motion:** width and colour jump to their value. The chart still advances, because it is the content.

## States

Start, buying, live, selling, sold and waiting, result, total, where this comes from, loading, and rounds unavailable. In a result: gain, loss, same, near the top, never sold; and for the detector: sold, held, never bought. Gains and losses are told by the figure and the words, never by colour alone.

Each state is checked on nine screens, from 1440 by 900 to 320 by 568 and three phones lying down, in both languages, and again with letters twice as large. `npm run e2e` fails if a word is cut or cannot be reached.

When the chart has less than 130 pixels it keeps its marks and drops its words, which are also above it.

## References

| Reference | What we took | What we left |
|---|---|---|
| Mercury thermometers | One column of colour is enough to read a state | The scale and its marks |
| Split-flap and scoreboard digits | A number can be the whole show | The retro look |
| Exchange screens | Nothing: they are the cliché to avoid | Candles, order books, green and red |
| Type specimens of variable fonts | Width carries emotion better than size | The parade of axes |

## Do not

Rounded cards, gradients, neon on black, uppercase labels, arrows on buttons, confetti, or sound that starts on its own.

`design/key-screen.html` is the first sketch, kept to show where the idea came from. The game in `web/` is the reference now.
