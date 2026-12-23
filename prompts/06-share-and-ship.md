# 06. Share and ship

**Read first:** `docs/DESIGN.md`, `CLAUDE.md`, and the finished site.

**Build:**

1. "Share my round": a GIF of the player's own round, made in the browser with `gifenc`, loaded only when asked. Flat colours, under 3 MB. Offer a still image when the device is slow.
2. The preview image for links, 1200 by 630, taken from a real round in both languages.
3. A thirty-second script for a screen recording: ready, the climb, the sale, the result, one line about the test.
4. The English README with a real capture, how it works, the numbers from `wys late`, the limits, and a line saying it was built with Claude Code.
5. Static hosting configuration with a strict content policy and long caching for hashed files.

**Do not:** publish, push or create accounts. Leave the exact commands written down for the owner to run.

**Before finishing:** search the repo and its history for keys, tokens, emails and local paths. Run every command in the README from a clean clone. Report the total weight of the first visit; the limit is 250 KB compressed.
