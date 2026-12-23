# 04. The screen

**Read first:** `docs/DESIGN.md`, `design/tokens.css`, `design/key-screen.html` (approved: it is the reference, not a suggestion), and `web/src/game`.

**Build:** the approved screen on top of the real game state.

1. The chart is drawn on our own canvas from the state. The figure, the texts and the button are HTML.
2. Width and colour use `ola`, as in the key screen. Nothing else moves.
3. All states in `DESIGN.md`, including loading, rounds unavailable, never sold, and the three detector results.
4. Fonts served from the project, reduced to the characters in use, with no visible jump while loading.
5. The button works with Enter and Space from the first moment. The result is announced to screen readers once.

**Do not:** redesign, add decoration, or use a chart library.

**Check with your own eyes:** capture 390, 768 and 1440 px in both languages for ready, live near the peak, gain, loss and failure. Compare with the key screen, list the differences and fix them. Do this at least three times.

**Done when:** tests and build pass, there are no console messages, movement holds 60 frames per second on a normal computer, axe reports no serious problems, and reduced motion was tried. Attach the captures.
