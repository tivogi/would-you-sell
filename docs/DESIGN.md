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

The dotted line is what you paid, always marked `$100`. Before it, paler, is the climb you did not own. Marks tell who did what by shape and not by colour: a circle for you, a square for the detector, a triangle for the peak. The hollow circle is where you pressed, and the solid ones are where you bought and where you were paid.

## The detector is a square

The square was its mark on the chart, and now it is its body. While it watches a rise, the square fills with ink as its suspicion grows, up to a dotted line. When it crosses the line it is stamped, "Looks staged", and stays so. No other solid block on the page looks like it except the button, and that is the point: one of them is what you do, and the other is what it says. The reasons are in [ADR 0010](adr/0010-show-what-the-detector-thinks.md).

Under the price, on the same clock, a lane shows the same suspicion with one bar per second. Bars under the line are pale and bars over it are ink. A thick pole goes from the words "The detector warned here" through the price to the bar that rang, so where, when and why are one drawing.

- The suspicion is a score from 0 to 100, never a percentage: it is not a probability.
- The square is large next to the amount on a wide screen, and small under it on a phone.
- The lane leaves when the chart has less than 170 pixels. The square and the words stay.

## It explains itself while it moves

The test is a stranger who watches forty-odd seconds of it without sound. The reasons are in [ADR 0009](adr/0009-explain-while-it-moves.md).

| When | What is shown | What the stranger should be able to say |
|---|---|---|
| Opening, 9 s | A real scam behind the title, with three captions on its line, and then where the detector saw it. After that, the task and the rival | A group agrees to buy at once, it jumps, they sell to the late ones and it falls |
| Buying, 5 s | The start of the rise with its price, and the warning of the detector | I am late, and the detector already says that it looks staged |
| Yours, 2 min | "Sell before it falls", the amount, and the rival: its square, its money, what it is doing and what it saw | I have to sell in time, and the detector is playing too |
| Sold | Both prices of the honest second, and what you would have had by waiting | The order takes a second, and after I left it went on |
| Result, 8 s | One sentence of verdict. The round again, stopping at every moment | What it was, who won and why |
| Total | The name of the scam, how often it hurts, what the detector is for, what it did in these five and what it cannot do | Why this matters |

**Captions** stand above the line, each one with a pole down to its moment. They form a staircase from left to right, so a pole never has to cross a text. In the first coin and in every result they are full sentences on a wide screen. In the other coins, and on phones, they are two or three words. When a screen is too low for all of them, the ones told first leave.

**The rival** has a fixed place: its square, its money, one of six states and one reason. It is watching, it warned and stays out, it bought with you, it stopped watching without a warning, it is selling, it has sold. The reason is how suspicious it is now or, once it warned, how many times the usual was traded.

Texts that are read while something moves have at most thirteen words. The names of the trade stay in "How it works".

## The second that hurts

A sale takes one second, and that second is the most honest part of the game. The price you pressed at stays on screen, the figure keeps moving, and then the words say both numbers: "You pressed at $133 and got $144", or $338 and $99. After that the chart goes on without you, ten times faster, with a second figure next to yours: what you would have if you had waited.

The result gives the two minutes 70% of the width and the thirteen that follow the rest, with a line between them. What was never yours is paler.

## Motion

| What moves | Why | How |
|---|---|---|
| Width of the figure | Shows the size of the gain | A spring without bounce, about 260 ms, that can change target at any time |
| Colour of the screen | Shows how far from calm you are | The same spring and the same clock |
| The title and the line on arrival | Teach what the scam is, and that letters can stretch with the price | The opening scam goes by once, with a pause at each caption. Any touch ends it |
| The ink in the square, and its stamp | Show how close the detector is to warning, and the instant in which it does | The level follows each second. The stamp lands in 0.3 s, once |
| The replay in the result | Names every moment of the round just played | It travels to each caption and waits there to be read |

The spring is `web/src/glide.ts`, a few lines of our own. The first version used a small library, `ola`, which breaks if the clock of the browser goes back. A critically damped spring has an exact formula, so it gives the same answer at 30 or 144 frames per second.

**Reduced motion:** width, colour and the ink of the square jump to their value, the stamp does not land, and the opening and the replay are shown finished, with all their captions. During the round the chart still advances, because it is the content.

## States

Opening, start, buying, live, selling, sold and waiting, result, total, how it works, loading, and rounds unavailable. A result says one of four things about the coin (a scam, a scam the detector missed, a rise of its own, a false alarm) and who won; and for the detector: never bought, sold, held. Gains and losses are told by the figure and the words, never by colour alone.

Each state is checked on ten screens, from 1440 by 900 to 320 by 568 and three phones lying down, in both languages, and again with letters twice as large. `npm run e2e` fails if a word is cut or cannot be reached.

The line of the chart never gets less than 60 pixels. When there is no room for the captions, whoever was told first leaves first, the line keeps its marks, and the words above say the same.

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
