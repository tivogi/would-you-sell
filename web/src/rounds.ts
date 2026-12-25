/** The file the pipeline hands over. Its full rules are in contracts/rounds.schema.json. */
export type Detector =
  | { action: 'skipped'; index: number } // the alarm rang before you bought, so it kept its money
  | { action: 'held' } // no alarm in time, so it never sold
  | { action: 'sold'; index: number } // the alarm rang with the coin in its hands
// `index` is the step of the alarm, counted from your purchase: zero or less when it rang before.

export interface Round {
  id: string
  kind: 'pump' | 'ordinary'
  coin: string
  boughtAt: number
  announcedAt: number | null
  detector: Detector
  before: { timesUsual: number; price: number } | null
  /** Ten seconds before the rise began and the five until your purchase, per step. */
  climb: number[]
  /** The two minutes you play. It starts at 1, which is what you paid. */
  price: number[]
  /** The thirteen minutes that follow, every ten seconds. */
  rest: number[]
}

export interface Document {
  version: 4
  stepMs: number
  delaySteps: number
  /** Steps between the start of the rise and the purchase. */
  waitSteps: number
  sources: { events: string; moreEvents: string; trades: string }
  facts: {
    late: { pumps: number; losing: number; losingAtOnce: number }
    /** `wait`: seconds until the alarm, in half of the ones it caught. */
    detector: { caught: number; falsePer100Days: number; wait: number }
  }
  opening: Round
  rounds: Round[]
}

export const PER_GAME = 5
export const STAKE = 100

/** Fifteen minutes after buying: what whoever never sold ends up with, for each dollar. */
export const later = (r: Round) => r.rest.at(-1)!

/** The step at which the detector's sale goes through, or null if it did not sell. */
export const detectorSale = (r: Round, delay: number) =>
  r.detector.action === 'sold' ? r.detector.index + delay : null

/** What the detector has at the end of the round for each dollar. */
export function detectorResult(r: Round, delay: number): number {
  if (r.detector.action === 'skipped') return 1
  const sale = detectorSale(r, delay)
  return sale === null ? later(r) : r.price[sale]!
}

export async function loadRounds(url: string): Promise<Document> {
  const answer = await fetch(url)
  if (!answer.ok) throw new Error(`rounds: ${answer.status}`)
  const body = (await answer.json()) as Document
  if (body.version !== 4 || body.rounds.length < PER_GAME) throw new Error('rounds: unknown version')
  return body
}
