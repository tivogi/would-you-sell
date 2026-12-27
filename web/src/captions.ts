/**
 * What is written on the chart: which moments, in which order, and where each text fits.
 * Pure: the words come from words.ts and stage.ts draws the result.
 */
import type { Document, Round } from './rounds.ts'
import { STAKE, detectorSale, later } from './rounds.ts'
import { money, type Language, type Words } from './words.ts'

export interface Caption {
  /** The step it points at. */
  at: number
  /** For a wide screen, and for a narrow one or somebody who already knows. */
  long: string
  short: string
  /** Told only from this step on, when it is not the one it points at. Its place is kept meanwhile. */
  from?: number
}

const seconds = (steps: number, doc: Document) => Math.round((steps * doc.stepMs) / 1000)

const topOf = (r: Round) => r.price.indexOf(Math.max(...r.price))

/** The three beats of the opening, tied to the rise that plays behind the title. Once it is over, where the detector saw it. */
export function beats(doc: Document, w: Words): Caption[] {
  const { detector, price } = doc.opening
  const out: Caption[] = [-2 * doc.waitSteps, 0, topOf(doc.opening)].map((at, i) => ({ at, long: w.beats[i]!, short: w.beats[i]! }))
  if (detector.action !== 'held') {
    const text = w.spotted(seconds(detector.index + doc.waitSteps, doc))
    out.push({ at: detector.index, long: text, short: text, from: price.length - 1 })
  }
  return out.sort((a, b) => a.at - b.at)
}

/** The moments of a round in the order they happened. `whole` adds what is only known at the end. */
export function moments(r: Round, doc: Document, w: Words, l: Language, sold: number | null, whole: boolean): Caption[] {
  const { long, short } = w.marks
  const say = (v: number) => money(v * STAKE, l)
  const out: Caption[] = []
  const add = (at: number, name: keyof Words['marks']['long'], value: string) =>
    out.push({ at, long: long[name](value), short: short[name](value) })

  const start = -doc.waitSteps
  add(start - 1, 'start', say(r.climb.at(start - 1)!)) // the last calm price
  if (r.detector.action === 'skipped') {
    const late = r.detector.index - start
    add(Math.max(-r.climb.length, r.detector.index), late < 0 ? 'before' : 'warned', String(seconds(late, doc)))
  }
  add(0, 'bought', String(seconds(doc.waitSteps, doc)))
  const sale = detectorSale(r, doc.delaySteps)
  if (r.detector.action === 'sold') {
    add(r.detector.index, 'detectorSold', say(r.price[sale!]!))
    if (!whole) out.at(-1)!.from = sale! // nobody knows the amount before the sale goes through
  }
  if (sold !== null) add(sold, 'sold', say(r.price[sold]!))
  if (whole) {
    const top = Math.max(...r.price)
    add(r.price.indexOf(top), 'top', say(top))
    add(r.price.length - 1 + r.rest.length, 'end', say(later(r)))
  }
  return out.sort((a, b) => a.at - b.at)
}

export interface Stop { at: number; go: number; stay: number }

/** A line that stops to be read: it reaches each stop in `go` ms and waits there for `stay`. */
export function tour(from: number, stops: Stop[], ms: number): number {
  for (const { at, go, stay } of stops) {
    if (ms < go) {
      const k = ms / go
      return from + (at - from) * k * k * (3 - 2 * k)
    }
    ms -= go + stay
    if (ms < 0) return at
    from = at
  }
  return from
}

/** The opening goes by in about nine seconds: calm, jump, fall, and where the detector saw it. */
const opening = (doc: Document): Stop[] => [
  { at: -doc.waitSteps, go: 900, stay: 1600 },
  { at: topOf(doc.opening), go: 2700, stay: 1000 },
  { at: doc.opening.price.length - 1, go: 1300, stay: 1600 },
]
export const openingAt = (doc: Document, ms: number) => tour(-doc.opening.climb.length, opening(doc), ms)
export const openingOver = (doc: Document, ms: number) => ms >= opening(doc).reduce((sum, s) => sum + s.go + s.stay, 0)

/** The round again, stopping at every moment that has a caption. */
export function replayAt(r: Round, marks: Caption[], ms: number): number {
  const last = r.price.length - 1
  const inside = [...new Set(marks.map((m) => m.at))].filter((at) => at < last)
  return tour(-r.climb.length, [
    ...inside.map((at) => ({ at, go: 550, stay: 800 })),
    { at: last, go: 700, stay: 0 },
    { at: last + r.rest.length, go: 900, stay: 0 },
  ], ms)
}

export interface Label { x: number; wide: number }
export const EDGE = 12
export const LONGEST = 21 // widest line, in letters of its own size
export const FLAG = 7 // between a pole and its text
const GAP = 16

/** Where a text starts: to the right of its pole, or as far left as the edge of the screen asks. */
export const left = (l: Label, screen: number) => Math.max(EDGE, Math.min(l.x + FLAG, screen - EDGE - l.wide))

/**
 * The row of each text above the line, counted from the top. The poles go down from the texts to
 * the line, so a text never stands where the pole of a higher one has to pass.
 */
export function rows(labels: Label[], screen: number): number[] {
  const out: number[] = []
  labels.forEach((l, j) => {
    const from = left(l, screen)
    const free = (row: number) => labels.slice(0, j).every((other, i) =>
      out[i]! < row ? other.x < from : left(other, screen) + other.wide + GAP <= Math.min(from, l.x))
    let row = 0
    while (row < j && !free(row)) row++
    out.push(row)
  })
  return out
}

/** Breaks a text into lines no wider than `room`. */
export function wrap(text: string, room: number, measure: (t: string) => number): string[] {
  const lines: string[] = []
  for (const word of text.split(' ')) {
    const longer = lines.length ? `${lines.at(-1)} ${word}` : word
    if (lines.length && measure(longer) <= room) lines[lines.length - 1] = longer
    else lines.push(word)
  }
  return lines
}
