/** The file the pipeline hands over. Its full rules are in contracts/rounds.schema.json. */
export type Detector = { watched: Watched[] } & (
  | { action: 'skipped'; index: number; timesUsual: number } // the alarm rang before you bought, so it kept its money
  | { action: 'held' } // no alarm in time, so it never sold
  | { action: 'sold'; index: number; timesUsual: number } // the alarm rang with the coin in its hands
)
// `index` is the step of the alarm, counted from your purchase: zero or less when it rang before.
// `timesUsual` is what was traded in the five seconds before it, against the usual five.

/** One minute of watching: a score per second, from 0 to 1. The first is known at the step `at`. */
export interface Watched { at: number; scores: number[] }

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
  version: 5
  stepMs: number
  delaySteps: number
  /** Steps between the start of the rise and the purchase. */
  waitSteps: number
  sources: { events: string; moreEvents: string; trades: string }
  facts: {
    late: { pumps: number; losing: number; losingAtOnce: number }
    /** `wait`: seconds until the alarm, in half of the ones it caught. It rings from `threshold` on. */
    detector: { caught: number; falsePer100Days: number; wait: number; threshold: number }
  }
  opening: Round
  rounds: Round[]
}

export const PER_GAME = 5
/** Steps in a second. The contract fixes how long a step is. */
export const SECOND = 4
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

/** Every second that was watched and is over at a step: when it ended and what the detector thought. */
export const scores = (r: Round, until: number): { at: number; score: number }[] =>
  r.detector.watched.flatMap((w) => w.scores.map((score, i) => ({ at: w.at + i * SECOND, score }))).filter(({ at }) => at <= until)

/** What it thinks now, or null when no rise is being watched. */
export function suspicion(r: Round, at: number): number | null {
  const last = scores(r, at).at(-1)
  return last && at < last.at + SECOND ? last.score : null
}

/** The most it has suspected so far. */
export const mostSuspicion = (r: Round, until = Infinity) => Math.max(0, ...scores(r, until).map((s) => s.score))

export async function loadRounds(url: string): Promise<Document> {
  const answer = await fetch(url)
  if (!answer.ok) throw new Error(`rounds: ${answer.status}`)
  const body = (await answer.json()) as Document
  if (body.version !== 5 || body.rounds.length < PER_GAME) throw new Error('rounds: unknown version')
  return body
}
