import type { Document, Round } from '../src/rounds.ts'

/** Ten calm seconds at half. Climbs from there for 20 steps. Then 100 steps: up to three times the price at 40, down to half. */
export function round(over: Partial<Round> = {}): Round {
  const price = Array.from({ length: 101 }, (_, i) => (i <= 40 ? 1 + i / 20 : 3 - ((i - 40) / 60) * 2.5))
  const climb = Array.from({ length: 60 }, (_, i) => 0.5 + Math.max(0, i - 40) / 40)
  return {
    id: 'AAA-20200101-000000', kind: 'pump', coin: 'AAA', boughtAt: 1_577_836_805_000, announcedAt: 1_577_836_800_000,
    detector: { action: 'sold', index: 20 }, before: { timesUsual: 12.3, price: 0.8 }, climb, price, rest: [0.55, 0.61], ...over,
  }
}

export const document = (rounds: Round[]): Document => ({
  version: 4, stepMs: 250, delaySteps: 4, waitSteps: 20,
  sources: { events: '', moreEvents: '', trades: '' },
  facts: { late: { pumps: 300, losing: 0.67, losingAtOnce: 0.57 }, detector: { caught: 0.88, falsePer100Days: 5.5, wait: 1 } },
  opening: round(), rounds,
})
