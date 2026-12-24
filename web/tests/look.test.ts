import { readFileSync } from 'node:fs'
import { describe, expect, test } from 'vitest'
import { COLOURS, NARROW, REST, WIDE, heat, width, type Rgb } from '../src/heat.ts'
import { Glide } from '../src/glide.ts'
import { PER_GAME, detectorResult, later, type Document } from '../src/rounds.ts'
import { WORDS, money, story } from '../src/words.ts'
import { round } from './helpers.ts'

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
  test('both languages say the same things', () => {
    const keys = (o: object): string[] => Object.entries(o).flatMap(([k, v]) => (v && typeof v === 'object' ? keys(v).map((x) => `${k}.${x}`) : [k]))
    expect(keys(WORDS.en)).toEqual(keys(WORDS.es))
  })
  test('a scam names who was already in, and an ordinary rise does not', () => {
    expect(story(round(), 0.672, 'es', true)).toEqual([
      'Era una estafa. El 1 de enero de 2020, un grupo de Telegram mandó a sus miembros a comprar AAA. En la hora anterior alguien ya había comprado 12 veces lo habitual, 20% más barato que vos.',
      'Sin vender, a los quince minutos te quedaban $61. Es lo común: en 67 de cada 100 estafas, el que no vende pierde plata.',
    ])
    expect(story(round({ rest: [1.4] }), 0.672, 'en', false)[1]).toContain('do not end like that')
    expect(story(round({ kind: 'ordinary', announcedAt: null, before: null }), 0.672, 'en', false)).toEqual([
      'It was not a known scam. Nobody recorded an announcement of AAA around 1 January 2020.',
      'After fifteen minutes it was worth $61.',
    ])
  })
  test('amounts are written as each language does', () => {
    expect([money(1008.4, 'es'), money(1008.4, 'en')]).toEqual(['$1.008', '$1,008'])
  })
})

describe('the published rounds', () => {
  const doc = JSON.parse(readFileSync(new URL('../public/rounds.json', import.meta.url), 'utf8')) as Document
  test('fill whole games, and each one mixes scams and ordinary rises', () => {
    expect(doc.version).toBe(3)
    expect(doc.rounds.length % PER_GAME).toBe(0)
    for (let i = 0; i < doc.rounds.length; i += PER_GAME) {
      const kinds = doc.rounds.slice(i, i + PER_GAME).map((r) => r.kind)
      expect(new Set(kinds).size).toBe(2)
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
