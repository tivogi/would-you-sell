import { describe, expect, test } from 'vitest'
import { FASTER, PAUSE, START, TOO_SOON, best, neverSelling, priceAt, rules, total, verdict, type State } from '../src/game.ts'
import { detectorResult } from '../src/rounds.ts'
import { document, round } from './helpers.ts'

const { next, save, restore } = rules(document(Array.from({ length: 10 }, (_, i) => round({ id: `R${i}` }))))
const at = (s: State, type: 'buy' | 'sell' | 'skip' | 'finish' | 'tick', now: number) => next(s, { type, now })
/** The order takes five seconds to arrive: whoever presses Buy at -4000 owns the coin at 1000. */
const CLIMB = 20 * 250
const bought = at(at(START, 'buy', 1000 - CLIMB), 'tick', 1000)

/** Buys at `from`, sells when the price has moved `steps`, and skips to the result. */
function playRound(s: State, from: number, steps: number): State {
  s = at(at(s, 'buy', from - CLIMB), 'tick', from)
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

  test('the price climbs for five seconds before the purchase, and nothing can be sold yet', () => {
    const pressed = at(START, 'buy', 1000 - CLIMB)
    expect(pressed).toMatchObject({ phase: 'buying', at: -20 })
    const half = at(pressed, 'tick', 1000 - CLIMB / 2)
    expect([half.phase, half.at, priceAt(round(), half.at)]).toEqual(['buying', -10, 0.75])
    expect(at(half, 'sell', 1000 - CLIMB / 2)).toEqual(half)
    expect(bought).toMatchObject({ phase: 'live', at: 0 })
  })

  test('a very quick sale counts', () => {
    expect(at(at(bought, 'tick', 1050), 'sell', 1050)).toMatchObject({ phase: 'selling', pressed: 0, sold: 4 })
  })

  test('pressing again while the order travels changes nothing', () => {
    const s = at(at(bought, 'tick', 4000), 'sell', 4000)
    expect(at(s, 'sell', 4100)).toEqual(s)
  })

  test('near the end, the order gets the last price', () => {
    const s = at(at(bought, 'tick', 1000 + 98 * 250), 'sell', 1000 + 98 * 250)
    expect(s.sold).toBe(100)
  })

  test('whoever never sells gets the price of fifteen minutes later', () => {
    const s = at(bought, 'tick', 1000 + 100 * 250)
    expect(s.phase).toBe('result')
    expect(s.outcomes[0]).toMatchObject({ sold: null, you: 0.61 })
    expect(neverSelling(s.outcomes)).toBe(0.61)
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
  expect(detectorResult(round({ detector: { action: 'held' } }), 4)).toBe(0.61)
})

test('the verdict measures what was made against what could be made', () => {
  const r = round()
  const possible = best(r, 4)
  expect(possible).toBe(3)
  const say = (you: number, sold: number | null = 10, most = possible) =>
    verdict({ round: r, pressed: sold, sold, you, detector: 1 }, most)
  expect([say(2.7), say(1.5), say(1.004), say(0.6), say(0.61, null)]).toEqual(['top', 'won', 'same', 'lost', 'never'])
  // $110 when it reached $120 is half of what there was, and $103 of $104 is nothing to boast about.
  expect([say(1.1, 10, 1.2), say(1.03, 10, 1.04)]).toEqual(['won', 'won'])
})

test('nobody can get a price that passed before an order could arrive', () => {
  const r = round({ price: [1, 5, 4, 3, 1.2, 1.1] })
  expect(best(r, 4)).toBe(1.2)
})

describe('a reload', () => {
  test('goes back to the last result, and replays a round cut in the middle', () => {
    let s = playRound(START, 100_000, 30)
    s = playRound(s, 200_000, 12)
    const cut = at(s, 'buy', 300_000)
    const back = restore(JSON.parse(JSON.stringify(save(cut))))
    expect(back).toMatchObject({ phase: 'result', turn: 1, outcomes: s.outcomes })
    expect(at(back, 'buy', TOO_SOON)).toMatchObject({ phase: 'buying', turn: 2 })
  })
  test('remembers a finished game and which one comes next', () => {
    let s: State = START
    for (let turn = 0; turn < 5; turn++) s = playRound(s, 100_000 * (turn + 1), 30)
    s = at(s, 'finish', s.since + TOO_SOON)
    expect(restore(save(s))).toMatchObject({ phase: 'total', game: 0, outcomes: s.outcomes })
    const second = at(s, 'buy', s.since + TOO_SOON)
    expect(at(restore(save(second)), 'buy', 0)).toMatchObject({ phase: 'buying', game: 1, turn: 0 })
  })
  test('ignores what belongs to other rounds', () => {
    expect(restore({ game: 0, over: false, played: [{ id: 'GONE', pressed: 1, sold: 5 }] })).toEqual(START)
  })
})

test('the price moves between two steps', () => {
  expect(priceAt(round(), 0.5)).toBeCloseTo(1.025)
  expect(priceAt(round(), 100)).toBe(0.5)
  expect(priceAt(round(), -0.5)).toBeCloseTo(0.9875)
})
