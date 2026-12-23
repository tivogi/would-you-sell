# Design

**Idea: greed has a temperature.** The whole screen is the thermometer. No black terminal, no neon, no candles.

## What people should feel

Calm, then warmth, then the pull of one more second. The interface never says "up is good".

## Signature

The amount of money is the picture. As it rises, the figure gets **wider**, not just larger in value, until it nearly touches the edge of the screen. When it falls, it narrows. The height never changes, so the width reads as pressure.

## Tokens

`design/tokens.css` holds them. Contrast was measured on the page.

| Name | Value | Meaning |
|---|---|---|
| Ice | `#DCE7EA` | Nothing is happening |
| Euphoria | `#FF6F91` | It is rising |
| Greed | `#FFB21A` | You should have left |
| Ash | `#A9B4BA` | It is over |
| Ink | `#1F2A44` | All text and the button |

**Type.** Anybody for the figure and the button, because its width axis runs from 50 to 150. Schibsted Grotesk for the rest.

## Layout

One figure, one shape, one button. The button is a fifth of the screen so that nobody has to aim. The right edge of the shape is now: to its right nothing is painted because nothing has happened.

## Motion

| What moves | Why | How |
|---|---|---|
| Width of the figure | Shows the size of the gain | `ola`, about 260 ms, can change target at any time |
| Colour of the screen | Shows how far from calm you are | `ola`, same clock |
| One breath on arrival | Teaches that the figure can stretch | Once, 420 ms out and 700 ms back |

`ola` 0.9 KB, MIT, version in `design/vendor`. It was chosen because the target changes several times per second and it bends towards the new one without restarting.

**Reduced motion:** width and colour jump to their value. The chart still advances, because it is the content.

Measured at 60 frames per second in a headless browser at 1440 by 900.

## States

Ready, live, selling, result with a gain, result with a loss (ash), never sold, detector stayed out, detector fooled, loading, rounds unavailable. Gains and losses are told by the figure and the words, never by colour alone.

## References

| Reference | What we took | What we left |
|---|---|---|
| Mercury thermometers | One column of colour is enough to read a state | The scale and its marks |
| Split-flap and scoreboard digits | A number can be the whole show | The retro look |
| Exchange screens | Nothing: they are the cliché to avoid | Candles, order books, green and red |
| Type specimens of variable fonts | Width carries emotion better than size | The parade of axes |

## Do not

Rounded cards, gradients, neon on black, uppercase labels, arrows on buttons, confetti, or sound that starts on its own.

Open `design/key-screen.html` to see it move. `?at=71` freezes a live moment, `?sold=95` opens a result, `?r=nav` and `?r=powr` load other rounds, `?l=en` switches language.
