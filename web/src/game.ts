/** The rules, without a screen: the same events always give the same game. */
import { PER_GAME, SECOND, STAKE, detectorResult, later, type Document, type Round } from './rounds.ts'

export type Phase =
  | 'start'
  | 'buying' // the rise has begun and your order is on its way
  | 'live' // the price moves and you may sell
  | 'selling' // you pressed, and the order takes one second
  | 'after' // your money is fixed and the rest goes by ten times faster
  | 'result'
  | 'total'

export interface Outcome {
  round: Round
  /** Steps. Both are null for whoever never sold. */
  pressed: number | null
  sold: number | null
  you: number
  detector: number
}

export interface State {
  phase: Phase
  game: number
  turn: number
  /** Clock at the start of the phase. */
  since: number
  /** Position in the round, in steps, with decimals. Below zero, you have not bought yet. */
  at: number
  pressed: number | null
  sold: number | null
  outcomes: Outcome[]
}

export interface Event {
  type: 'buy' | 'sell' | 'skip' | 'finish' | 'tick'
  now: number
}

export const TOO_SOON = 800 // ms. The second tap of a double tap does not skip a screen
export const PAUSE = 1500 // ms to read what one second did to your price
export const FASTER = 10
const READING = new Set<Phase>(['after', 'result', 'total'])

export const START: State = {
  phase: 'start', game: 0, turn: 0, since: 0, at: 0, pressed: null, sold: null, outcomes: [],
}

export function rules(doc: Document) {
  const { stepMs, delaySteps, waitSteps, rounds } = doc
  const games = Math.floor(rounds.length / PER_GAME)
  const roundOf = (s: State) => rounds[(s.game % games) * PER_GAME + s.turn]!
  const last = (s: State) => roundOf(s).price.length - 1

  const buy = (s: State, turn: number, now: number, fresh?: Partial<State>): State => {
    return { ...s, phase: 'buying', turn, since: now, at: -waitSteps, pressed: null, sold: null, ...fresh }
  }

  /** Whoever has not sold when the two minutes end gets the price of fifteen minutes later. */
  const outcome = (round: Round, pressed: number | null, sold: number | null): Outcome => ({
    round, pressed, sold,
    you: sold === null ? later(round) : round.price[sold]!,
    detector: detectorResult(round, delaySteps),
  })

  const close = (s: State, now: number): State => ({
    ...s, phase: 'result', since: now, at: last(s), outcomes: [...s.outcomes, outcome(roundOf(s), s.pressed, s.sold)],
  })

  function tick(s: State, now: number): State {
    const passed = now - s.since
    if (s.phase === 'buying') {
      const at = passed / stepMs - waitSteps
      return at >= 0 ? tick({ ...s, phase: 'live', since: s.since + waitSteps * stepMs, at: 0 }, now) : { ...s, at }
    }
    if (s.phase === 'live') {
      const at = passed / stepMs
      return at >= last(s) ? close(s, now) : { ...s, at }
    }
    if (s.phase === 'selling') {
      const at = passed / stepMs
      return at >= s.sold! ? { ...s, phase: 'after', since: now, at: s.sold! } : { ...s, at }
    }
    if (s.phase === 'after') {
      const at = s.sold! + (Math.max(0, passed - PAUSE) * FASTER) / stepMs
      return at >= last(s) ? close(s, now) : { ...s, at }
    }
    return s
  }

  function next(s: State, { type, now }: Event): State {
    if (type === 'tick') return tick(s, now)
    if (READING.has(s.phase) && now - s.since < TOO_SOON) return s
    if (type === 'sell' && s.phase === 'live') {
      const pressed = Math.floor(s.at)
      return { ...s, phase: 'selling', pressed, sold: Math.min(last(s), pressed + delaySteps) }
    }
    if (type === 'skip' && s.phase === 'after') return close(s, now)
    if (type === 'buy') {
      if (s.phase === 'start') return buy(s, 0, now)
      if (s.phase === 'result' && s.turn < PER_GAME - 1) return buy(s, s.turn + 1, now)
      if (s.phase === 'total') return buy(s, 0, now, { game: s.game + 1, outcomes: [] })
    }
    if (type === 'finish' && s.phase === 'result' && s.turn === PER_GAME - 1)
      return { ...s, phase: 'total', since: now }
    return s
  }

  /** What a page has to remember to survive a reload: the coins already played, and nothing else. */
  const save = (s: State): Saved => ({
    game: s.game,
    over: s.phase === 'total',
    played: s.outcomes.map((o) => ({ id: o.round.id, pressed: o.pressed, sold: o.sold })),
  })

  /** Back to the last result. A round cut in the middle is played again. */
  function restore(saved: Saved): State {
    const game = Math.max(0, Math.floor(saved.game))
    const five = rounds.slice((game % games) * PER_GAME, ((game % games) + 1) * PER_GAME)
    const { played } = saved
    if (played.length > PER_GAME || played.some((p, i) => p.id !== five[i]!.id)) return START
    if (!played.length) return { ...START, game }
    const outcomes = played.map((p, i) => outcome(five[i]!, p.pressed, p.sold))
    const { pressed, sold } = played.at(-1)!
    const phase = saved.over && played.length === PER_GAME ? 'total' : 'result'
    return { phase, game, turn: played.length - 1, since: 0, at: five[0]!.price.length - 1, pressed, sold, outcomes }
  }

  return { next, roundOf, games, save, restore }
}

export interface Saved {
  game: number
  over: boolean
  played: { id: string; pressed: number | null; sold: number | null }[]
}

export type Rules = ReturnType<typeof rules>

/**
 * Price between two steps, so that the movement is continuous. Steps below zero are the climb, and
 * those after the two minutes are the thirteen that followed.
 */
export function priceAt(r: Round, at: number): number {
  const all = r.price.length + r.rest.length - 1
  const step = (i: number) =>
    i < 0 ? r.climb[Math.max(0, r.climb.length + i)]!
    : i < r.price.length ? r.price[i]! : r.rest[Math.min(i, all) - r.price.length]!
  const i = Math.floor(at)
  return step(i) + (step(i + 1) - step(i)) * (at - i)
}

export type Doing = 'watching' | 'out' | 'in' | 'kept' | 'selling' | 'sold'
/** The alarm has rung, and once it rings it stays so. */
export const rang = (does: Doing) => does === 'out' || does === 'selling' || does === 'sold'

/** What the detector is doing at a step, and what it has for each dollar. */
export function rival(r: Round, at: number, delay: number): { does: Doing; has: number } {
  const d = r.detector
  if (d.action === 'skipped') return { does: at < d.index ? 'watching' : 'out', has: 1 }
  if (at < 0) return { does: 'watching', has: 1 }
  const now = r.price[Math.min(r.price.length - 1, Math.floor(at))]!
  if (d.action === 'held' || at < d.index) return { does: watching(r, at) ? 'in' : 'kept', has: now }
  return at < d.index + delay ? { does: 'selling', has: now } : { does: 'sold', has: r.price[d.index + delay]! }
}

/** It looks at every sharp rise for one minute, and then stops. Another rise makes it look again. */
const watching = (r: Round, at: number) =>
  r.detector.watched.some((w) => at < w.at + w.scores.length * SECOND && at >= w.at - SECOND)

/** Who took more home, in the whole dollars that are read on the screen. */
export function winner(o: Outcome): 'you' | 'detector' | 'even' {
  const gap = Math.round(o.you * STAKE) - Math.round(o.detector * STAKE)
  return gap > 0 ? 'you' : gap < 0 ? 'detector' : 'even'
}

export const total = (outcomes: Outcome[], who: 'you' | 'detector') =>
  outcomes.reduce((sum, o) => sum + o[who], 0)
export const neverSelling = (outcomes: Outcome[]) => outcomes.reduce((sum, o) => sum + later(o.round), 0)
