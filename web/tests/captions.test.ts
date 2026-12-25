import { readFileSync } from 'node:fs'
import { describe, expect, test } from 'vitest'
import { EDGE, LONGEST, beats, left, moments, openingAt, replayAt, rows, tour, wrap, type Label } from '../src/captions.ts'
import type { Document } from '../src/rounds.ts'
import { WORDS } from '../src/words.ts'
import { document, round } from './helpers.ts'

const doc = JSON.parse(readFileSync(new URL('../public/rounds.json', import.meta.url), 'utf8')) as Document

describe('the moments of a round', () => {
  const said = (r = round(), sold: number | null = 10, whole = true) =>
    moments(r, document([r]), WORDS.es, 'es', sold, whole).map((m) => [m.at, m.long])
  test('are told in the order in which they happened', () => {
    expect(said(round({ detector: { action: 'skipped', index: -16 } }))).toEqual([
      [-21, 'Acá empezó la suba: valía $50'],
      [-16, 'Acá avisó el detector, 1 s después'],
      [0, 'Acá compraste, 5 s tarde'],
      [10, 'Acá vendiste: $150'],
      [40, 'Lo más alto: $300'],
      [102, 'A los 15 minutos: $61'],
    ])
  })
  test('do not tell the end before it comes', () => {
    expect(said(round(), null, false).at(-1)).toEqual([24, 'Acá avisó el detector y vendió: $220'])
  })
  test('an alarm older than the picture stands at its edge', () => {
    expect(said(round({ detector: { action: 'skipped', index: -92 } }))[0]).toEqual([-60, 'El detector ya había avisado'])
  })
})

describe('a tour', () => {
  test('stops where there is something to read, and never goes back', () => {
    const at = (ms: number) => tour(0, [{ at: 10, go: 100, stay: 50 }, { at: 30, go: 100, stay: 0 }], ms)
    expect([at(0), at(50), at(100), at(149), at(200), at(250), at(9999)]).toEqual([0, 5, 10, 10, 20, 30, 30])
  })
  test('the opening is over in less than nine seconds', () => {
    expect(openingAt(doc, WORDS.es, 9000)).toBe(doc.opening.price.length - 1)
  })
  test('every replay ends fifteen minutes later, in less than ten seconds', () => {
    for (const r of doc.rounds) {
      const marks = moments(r, doc, WORDS.es, 'es', 200, true)
      expect(replayAt(r, marks, 10_000)).toBe(r.price.length - 1 + r.rest.length)
    }
  })
})

/** About how wide the letters are, for their size. */
const EACH = 0.5

test('no caption covers another, and no pole crosses one, on any round', () => {
  for (const screen of [320, 390, 768, 1440])
    for (const l of ['es', 'en'] as const) {
      const size = screen < 700 ? 15 : 19
      const measure = (t: string) => t.length * size * EACH
      const lay = (all: { at: number; long: string; short: string }[], x: (at: number) => number): Label[] =>
        all.map((m) => ({ x: x(m.at), wide: Math.max(...wrap(screen < 700 ? m.short : m.long, Math.min(screen - 2 * EDGE, size * LONGEST), measure).map(measure)) }))
      const check = (labels: Label[]) => {
        const row = rows(labels, screen)
        labels.forEach((a, i) => labels.slice(i + 1).forEach((b, k) => {
          const j = i + 1 + k
          const from = left(b, screen)
          if (row[j] === row[i]) expect(left(a, screen) + a.wide).toBeLessThan(from)
          // On the narrowest screens a pole may pass behind a text, which has a border to be read.
          if (row[j]! > row[i]! && screen > 360) expect(a.x).toBeLessThan(from)
          if (row[j]! < row[i]!) expect(left(a, screen) + a.wide).toBeLessThan(b.x)
        }))
      }
      check(lay(beats(doc, WORDS[l]), (at) => ((at + 60) / 539) * screen))
      for (const r of doc.rounds)
        for (const sold of [4, 60, 200, 470]) {
          const last = r.price.length - 1
          const two = screen * 0.7
          check(lay(moments(r, doc, WORDS[l], l, sold, true), (at) =>
            at <= last ? ((at + 60) / (60 + last)) * two : two + ((at - last) / r.rest.length) * (screen - two)))
        }
    }
})

test('a text is broken between words', () => {
  expect(wrap('uno dos tres', 7, (t) => t.length)).toEqual(['uno dos', 'tres'])
})
