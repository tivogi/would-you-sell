import type { Detector, Document, Round } from '../src/rounds.ts'

/** It watches for a minute, from one second after the start of the rise. The alarm rings at 20: the tenth score. */
const watched = [{ at: -16, scores: Array.from({ length: 60 }, (_, i) => (i < 9 ? 0.3 : 0.9)) }]
const timesUsual = 1234.5
const sold: Detector = { action: 'sold', index: 20, timesUsual, watched }
export const skipped = (index: number): Detector => ({ action: 'skipped', index, timesUsual, watched: [{ at: -16, scores: Array<number>(60).fill(0.9) }] })
export const held: Detector = { action: 'held', watched: [{ at: -16, scores: Array.from({ length: 60 }, (_, i) => (i === 5 ? 0.487 : 0.1)) }] }

/** Ten calm seconds at half. Climbs from there for 20 steps. Then 100 steps: up to three times the price at 40, down to half. */
export function round(over: Partial<Round> = {}): Round {
  const price = Array.from({ length: 101 }, (_, i) => (i <= 40 ? 1 + i / 20 : 3 - ((i - 40) / 60) * 2.5))
  const climb = Array.from({ length: 60 }, (_, i) => 0.5 + Math.max(0, i - 40) / 40)
  return {
    id: 'AAA-20200101-000000', kind: 'pump', coin: 'AAA', boughtAt: 1_577_836_805_000, announcedAt: 1_577_836_800_000,
    detector: sold, before: { timesUsual: 12.3, price: 0.8 }, climb, price, rest: [0.55, 0.61], ...over,
  }
}

export const document = (rounds: Round[]): Document => ({
  version: 5, stepMs: 250, delaySteps: 4, waitSteps: 20,
  sources: { events: '', moreEvents: '', trades: '' },
  facts: { late: { pumps: 300, losing: 0.67, losingAtOnce: 0.57 }, detector: { caught: 0.88, falsePer100Days: 5.5, wait: 1, threshold: 0.755 } },
  opening: round(), rounds,
})
