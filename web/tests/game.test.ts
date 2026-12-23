import { describe, expect, test } from 'vitest'
import { FASTER, PAUSE, START, TOO_SOON, priceAt, rules, total, verdict, type State } from '../src/game.ts'
import { detectorResult } from '../src/rounds.ts'
import { document, round } from './helpers.ts'

const { next } = rules(document(Array.from({ length: 10 }, (_, i) => round({ id: `R${i}` }))))
const at = (s: State, type: 'buy' | 'sell' | 'skip' | 'finish' | 'tick', now: number) => next(s, { type, now })
const bought = at(START, 'buy', 1000)

/** Buys at `from`, sells when the price has moved `steps`, and skips to the result. */
function playRound(s: State, from: number, steps: number): State {
  s = at(s, 'buy', from)
  const press = from + steps * 250
  s = at(at(s, 'tick', press), 'sell', press)
  s = at(s, 'tick', press + 1000)
  return at(s, 'skip', press + 1000 + TOO_SOON)
}

describe('selling', () => {
  test('goes through one second later, at the price of that moment', () => {
    const s = at(at(bought, 'tick', 1000 + 30 * 250), 'sell', 1000 + 30 * 250)
    expect([s.phase, s.pressed, s.sold]).toEqual(['selling', 30, 34])
    const done = at(s, 'tick', 1000 + 34 * 250)
    expect(done.phase).toBe('after')
    expect(at(done, 'skip', done.since + TOO_SOON).outcomes[0]!.you).toBe(round().price[34])
  })

  test('the second tap on Buy is not a sale', () => {
    expect(at(at(bought, 'tick', 1150), 'sell', 1150)).toMatchObject({ phase: 'live', pressed: null })
  })

  test('pressing again while the order travels changes nothing', () => {
    const s = at(at(bought, 'tick', 4000), 'sell', 4000)
    expect(at(s, 'sell', 4100)).toEqual(s)
  })

  test('near the end, the order gets the last price', () => {
    const s = at(at(bought, 'tick', 1000 + 98 * 250), 'sell', 1000 + 98 * 250)
    expect(s.sold).toBe(100)
  })

  test('whoever never sells keeps the last price', () => {
    const s = at(bought, 'tick', 1000 + 100 * 250)
    expect(s.phase).toBe('result')
    expect(s.outcomes[0]).toMatchObject({ sold: null, you: 0.5 })
  })
})

test('after the sale there is time to read, and then the rest goes by ten times faster', () => {
  const sold = at(at(at(bought, 'tick', 6000), 'sell', 6000), 'tick', 7000)
  expect(at(sold, 'tick', 7000 + PAUSE).at).toBe(sold.sold)
  expect(at(sold, 'tick', 7000 + PAUSE + 250).at).toBe(sold.sold! + FASTER)
  expect(at(sold, 'tick', 7000 + PAUSE + 60_000).phase).toBe('result')
})

test('a game is five coins, and the next one brings new coins', () => {
  let s: State = START
  const seen: string[] = []
  for (let turn = 0; turn < 5; turn++) {
    s = playRound(s, 100_000 * (turn + 1), 30)
    seen.push(s.outcomes.at(-1)!.round.id)
  }
  expect(seen).toEqual(['R0', 'R1', 'R2', 'R3', 'R4'])
  const later = s.since + TOO_SOON
  expect(at(s, 'buy', later)).toEqual(s)
  s = at(s, 'finish', later)
  expect(s.phase).toBe('total')
  expect(total(s.outcomes, 'you')).toBeCloseTo(5 * round().price[34]!)
  s = playRound(s, 900_000, 30)
  expect(s.outcomes.map((o) => o.round.id)).toEqual(['R5'])
})

test('the detector gets the same delay as you, and can stay out', () => {
  expect(detectorResult(round(), 4)).toBe(round().price[24])
  expect(detectorResult(round({ detector: { action: 'skipped' } }), 4)).toBe(1)
  expect(detectorResult(round({ detector: { action: 'held' } }), 4)).toBe(0.5)
})

test('the verdict says what happened', () => {
  const r = round()
  const say = (you: number, sold: number | null = 10) => verdict({ round: r, pressed: sold, sold, you, detector: 1 })
  expect([say(2.9), say(1.5), say(1.01), say(0.6), say(0.5, null)]).toEqual(['top', 'won', 'same', 'lost', 'never'])
})

test('the price moves between two steps', () => {
  expect(priceAt(round(), 0.5)).toBeCloseTo(1.025)
  expect(priceAt(round(), 100)).toBe(0.5)
})
