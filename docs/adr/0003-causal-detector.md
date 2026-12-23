# 0003. The detector is causal, nameless and tested against leaks

**Status:** accepted, 2026-12-23

## Context

Anomaly detectors on past data often look excellent because a feature uses the future: a centred window, or a scale computed over the whole day. The second classic failure is a rule that recognises known cases by name.

## Decision

1. Features at second *t* use only what happened up to *t*.
2. The detector functions do not accept a name, a date or an id.
3. A test recomputes every feature with the future hidden and requires identical values.
4. A second test feeds two deliberate leaks to the first one and requires it to fail.

## Alternatives

- **Trust in code review:** this mistake survives reviews because the code looks normal.
- **A train and test split only:** it does not reveal a leak inside a feature.

## Consequences

Some useful tricks are not available, and the measured quality is lower than a leaky model would show. It is also real.
