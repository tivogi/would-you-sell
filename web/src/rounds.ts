/** The file the pipeline hands over. Its full rules are in contracts/rounds.schema.json. */
export type Detector =
  | { action: 'skipped' } // the alarm rang before you bought, so it kept its money
  | { action: 'held' } // it saw nothing
  | { action: 'sold'; index: number } // it decided at `index`

export interface Round {
  id: string
  kind: 'pump' | 'ordinary'
  coin: string
  boughtAt: number
  announcedAt: number | null
  detector: Detector
  before: { timesUsual: number; price: number } | null
  later: number
  price: number[]
}

export interface Document {
  version: 2
  stepMs: number
  delaySteps: number
  sources: { events: string; moreEvents: string; trades: string }
  facts: {
    late: { pumps: number; losing: number }
    detector: { caught: number; falsePer100Days: number }
  }
  opening: Round
  rounds: Round[]
}

export const PER_GAME = 5
export const STAKE = 100

/** The step at which the detector's sale goes through, or null if it did not sell. */
export const detectorSale = (r: Round, delay: number) =>
  r.detector.action === 'sold' ? r.detector.index + delay : null

/** What the detector has at the end of the round for each dollar. */
export function detectorResult(r: Round, delay: number): number {
  if (r.detector.action === 'skipped') return 1
  return r.price[detectorSale(r, delay) ?? r.price.length - 1]!
}

export async function loadRounds(url: string): Promise<Document> {
  const answer = await fetch(url)
  if (!answer.ok) throw new Error(`rounds: ${answer.status}`)
  const body = (await answer.json()) as Document
  if (body.version !== 2 || body.rounds.length < PER_GAME) throw new Error('rounds: unknown version')
  return body
}
