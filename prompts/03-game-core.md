# 03. Web project and game rules

**Read first:** `CLAUDE.md`, `docs/ARCHITECTURE.md`, `contracts/rounds.schema.json`, and open `design/key-screen.html` in a browser.

**Build** in `web/`, with Vite, React and strict TypeScript:

1. Types generated from the schema by a script, plus a small runtime check when the file is loaded.
2. `game/` as pure TypeScript with no React and no clock: `reduce(state, action)`. States: `loading`, `failed`, `ready`, `live`, `selling`, `result`. The time arrives as an action.
3. A deck that shows every round once before repeating, starts with the NEBL round, and never plays the same kind more than three times in a row.
4. `texts/es.ts` and `texts/en.ts` with the same type, so a missing text is a compile error.
5. A plain page that plays a full round, only to prove the rules. No styling yet.

**Tests with Vitest:** selling at step *n* pays the price of step *n* + 4; selling near the end is clamped; two quick clicks sell once; a tab hidden for a while resumes at the right step; the order of the deck; a damaged file ends in `failed`.

**Do not:** add a state library, a router, a UI kit or a chart library.

**Done when:** `npm test`, `npm run typecheck`, `npm run lint` and `npm run build` pass, and you played one round. Add these jobs to CI.
