import { readFileSync } from 'node:fs'
import { describe, expect, test } from 'vitest'
import { COLOURS, NARROW, REST, WIDE, heat, width, type Rgb } from '../src/heat.ts'
import { Glide } from '../src/glide.ts'
import { PER_GAME, detectorResult, later, scores, type Document, type Round } from '../src/rounds.ts'
import { WORDS, facts, money, verdict } from '../src/words.ts'
import { document, held, round, skipped } from './helpers.ts'

const light = (c: Rgb) => {
  const [r, g, b] = c.map((v) => ((v /= 255) <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4)) as Rgb
  return 0.2126 * r + 0.7152 * g + 0.0722 * b
}
const contrast = (a: Rgb, b: Rgb) => (Math.max(light(a), light(b)) + 0.05) / (Math.min(light(a), light(b)) + 0.05)

describe('heat', () => {
  test('starts as ice, and losing money turns it to ash', () => {
    expect(heat(1, 1)).toEqual(COLOURS.ice)
    expect(heat(0.8, 1)).toEqual(COLOURS.ash)
    expect(heat(1.2, 4)).toEqual(COLOURS.ash)
  })
  test('a rise of 15% can already be seen, and doubling the money is almost as hot as it gets', () => {
    const far = (a: Rgb, b: Rgb) => Math.hypot(...a.map((v, i) => v - b[i]!))
    expect(far(heat(1.15, 1.15), COLOURS.ice)).toBeGreaterThan(60)
    expect(far(heat(2.2, 2.2), COLOURS.greed)).toBeLessThan(1)
  })
  test('ink can be read on every temperature', () => {
    for (let peak = 1; peak < 11; peak += 0.25)
      for (let price = 0.3; price <= peak; price += 0.1) expect(contrast(heat(price, peak), COLOURS.ink)).toBeGreaterThan(4.5)
  })
})

test('the letters only get wider as the price rises', () => {
  const widths = Array.from({ length: 100 }, (_, i) => width(0.4 + i * 0.06))
  expect(widths).toEqual([...widths].sort((a, b) => a - b))
  expect([width(0.4), width(1), width(9)]).toEqual([NARROW, REST, WIDE])
})

describe('movement', () => {
  const run = (g: Glide<'v'>, to: number, from: number, ms: number) => {
    const path: number[] = []
    for (let t = from; t <= from + ms; t += 16) path.push(g.towards({ v: to }, t).v)
    return path
  }
  test('arrives without passing the target', () => {
    const path = run(new Glide({ v: 0 }, 260), 1, 0, 400)
    expect(path).toEqual([...path].sort((a, b) => a - b))
    expect(path.at(-1)).toBeGreaterThan(0.98)
    expect(Math.max(...path)).toBeLessThanOrEqual(1)
  })
  test('a target that changes on the way does not make it jump', () => {
    const g = new Glide({ v: 0 }, 260)
    const path = [...run(g, 1, 0, 100), ...run(g, -1, 112, 400)]
    const steps = path.slice(1).map((v, i) => Math.abs(v - path[i]!))
    expect(Math.max(...steps)).toBeLessThan(0.25)
  })
  test('a clock that goes back does not break it', () => {
    const g = new Glide({ v: 0 }, 260)
    g.towards({ v: 1 }, 1000)
    expect(Number.isFinite(g.towards({ v: 1 }, 200).v)).toBe(true)
  })
})

describe('words', () => {
  const plain = round({ kind: 'ordinary', announcedAt: null, before: null, detector: held })
  test('both languages say the same things', () => {
    const keys = (o: object): string[] => Object.entries(o).flatMap(([k, v]) => (v && typeof v === 'object' ? keys(v).map((x) => `${k}.${x}`) : [k]))
    expect(keys(WORDS.en)).toEqual(keys(WORDS.es))
  })
  test('a round says what it was, what the detector saw and who was already in', () => {
    const doc = document([])
    expect(facts(round(), doc, 'es')).toEqual([
      'AAA, 1 de enero de 2020: un grupo de Telegram mandó a comprarla.',
      'El detector avisó a los 10 s: en cinco segundos se operó 1.200 veces lo habitual.',
      'En la hora anterior alguien ya compraba, 20% más barato que vos.',
    ])
    expect(facts(round({ before: null }), doc, 'en')).toHaveLength(2)
    expect(facts({ ...plain, detector: skipped(-80) }, doc, 'en')[1]).toBe('The detector was wrong: it warned before this rise, because 1,200 times the usual changed hands.')
    expect(facts(round({ detector: held }), doc, 'es')[1]).toBe('Al detector se le escapó: llegó a sospechar 48 de 100 y avisa desde 76.')
    expect(facts(plain, doc, 'en')).toEqual([
      'AAA, 1 January 2020: nobody recorded an announcement.',
      'It did not look staged to the detector: its suspicion got to 48 of 100, and it warns from 76.',
    ])
  })
  test('the verdict says what it was, who won and why, and owns the mistakes of the detector', () => {
    const say = (r: Round, you: number, detector: number) => verdict({ round: r, pressed: 1, sold: 5, you, detector }, 'es')
    const out = skipped(-16)
    expect(say(round({ detector: out }), 0.8, 1)).toBe('Era una estafa. Te ganó el detector: avisó y no entró.')
    expect(say({ ...plain, detector: out }, 1.2, 1)).toBe('Esta subió sola: fue una falsa alarma. Le ganaste al detector, que no quiso entrar.')
    expect(say(plain, 0.9, 0.9)).toBe('Esta subió sola. Empataste con el detector, que no avisó.')
    expect(say(round({ detector: held }), 0.9, 0.5)).toContain('no la vio')
  })
  test('what is read while something moves is short, and has no jargon', () => {
    for (const w of [WORDS.es, WORDS.en]) {
      const { long, short } = w.marks
      const moving = [...w.beats, w.spotted(2), w.task, w.rival, w.purpose, w.waking, w.stamp.join(' '), w.level(8, 76), w.most(8, 76), w.because('1,200'), ...Object.values(w.alarm), ...Object.values(w.does), ...[long, short].flatMap((m) => Object.values(m).map((f) => f('$100'))),
        ...Object.values(w.was), ...Object.values(w.winner).flatMap((o) => Object.values(o))]
      for (const text of moving) {
        expect(text.split(' ').length, text).toBeLessThanOrEqual(13)
        expect(text).not.toMatch(/pump|roc|vwap|volum|token|trad(e|ing)/i)
      }
    }
  })
  test('amounts are written as each language does', () => {
    expect([money(1008.4, 'es'), money(1008.4, 'en')]).toEqual(['$1.008', '$1,008'])
  })
})

describe('the published rounds', () => {
  const doc = JSON.parse(readFileSync(new URL('../public/rounds.json', import.meta.url), 'utf8')) as Document
  test('fill whole games, and each one mixes scams and ordinary rises', () => {
    expect(doc.version).toBe(5)
    expect(doc.rounds.length % PER_GAME).toBe(0)
    for (let i = 0; i < doc.rounds.length; i += PER_GAME) {
      const kinds = doc.rounds.slice(i, i + PER_GAME).map((r) => r.kind)
      expect(new Set(kinds).size).toBe(2)
    }
  })
  test('show the alarm where the suspicion crosses the line, and nowhere else', () => {
    for (const r of [doc.opening, ...doc.rounds]) {
      const over = scores(r, Infinity).find((s) => s.score >= doc.facts.detector.threshold)?.at ?? null
      // An alarm from before the picture has no bar of its own.
      expect(over, r.id).toBe(r.detector.action === 'held' ? null : r.detector.index < -r.climb.length ? over : r.detector.index)
    }
  })
  test('do not teach that scams pay, nor that waiting does', () => {
    const pumps = doc.rounds.filter((r) => r.kind === 'pump')
    expect(pumps.filter((r) => later(r) < 1).length / pumps.length).toBeGreaterThan(0.5)
    expect(later(doc.rounds[0]!)).toBeLessThan(1)
    const all = (value: (r: Document['rounds'][number]) => number) => doc.rounds.reduce((sum, r) => sum + value(r), 0) / doc.rounds.length
    expect(all(later)).toBeLessThan(1)
    expect(all(later)).toBeLessThan(all((r) => detectorResult(r, doc.delaySteps)))
  })
})
