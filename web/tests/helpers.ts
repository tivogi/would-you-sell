import type { Document, Round } from '../src/rounds.ts'

/** A round of 100 steps: up to three times the price at step 40, then down to half. */
export function round(over: Partial<Round> = {}): Round {
  const price = Array.from({ length: 101 }, (_, i) => (i <= 40 ? 1 + i / 20 : 3 - ((i - 40) / 60) * 2.5))
  return {
    id: 'AAA-20200101-000000', kind: 'pump', coin: 'AAA', boughtAt: 1_577_836_805_000, announcedAt: 1_577_836_800_000,
    detector: { action: 'sold', index: 20 }, before: { timesUsual: 12.3, price: 0.8 }, later: 0.61, price, ...over,
  }
}

export const document = (rounds: Round[]): Document => ({
  version: 2, stepMs: 250, delaySteps: 4,
  sources: { events: '', moreEvents: '', trades: '' },
  facts: { late: { pumps: 300, losing: 0.67 }, detector: { caught: 0.88, falsePer100Days: 5.5 } },
  opening: round(), rounds,
})
