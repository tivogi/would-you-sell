# 0004. Precompute the rounds and serve a static site

**Status:** accepted, 2026-12-23

## Context

The past does not change, so there is nothing to compute when someone visits.

## Decision

The pipeline writes `rounds.json`, validated against a schema. The site is static files.

## Alternatives

- **An API that serves rounds:** a server to pay for, watch and secure, with no benefit.
- **Compute in the browser:** megabytes of trades per round, and the detector would have to exist twice.

## Consequences

Hosting is free and the page works even if the sources disappear. A new round needs a new build. The answers are visible to anyone who opens the JSON, which is acceptable in a game without prizes.
