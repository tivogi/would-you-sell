/** The rules, without a screen: the same events always give the same game. */
import { PER_GAME, detectorResult, type Document, type Round } from './rounds.ts'

export type Phase =
  | 'start'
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
  /** Position in the round, in steps, with decimals. */
  at: number
  pressed: number | null
  sold: number | null
  outcomes: Outcome[]
}

export interface Event {
  type: 'buy' | 'sell' | 'skip' | 'finish' | 'tick'
  now: number
}

export const TOO_SOON = 800 // ms. The second tap of a double tap answers nothing
export const PAUSE = 1500 // ms to read what one second did to your price
export const FASTER = 10

export const START: State = {
  phase: 'start', game: 0, turn: 0, since: 0, at: 0, pressed: null, sold: null, outcomes: [],
}

export function rules(doc: Document) {
  const { stepMs, delaySteps, rounds } = doc
  const games = Math.floor(rounds.length / PER_GAME)
  const roundOf = (s: State) => rounds[(s.game % games) * PER_GAME + s.turn]!
  const last = (s: State) => roundOf(s).price.length - 1

  const buy = (s: State, turn: number, now: number, fresh?: Partial<State>): State => ({
    ...s, phase: 'live', turn, since: now, at: 0, pressed: null, sold: null, ...fresh,
  })

  const close = (s: State, now: number): State => {
    const round = roundOf(s)
    const you = round.price[s.sold ?? last(s)]!
    const outcome = { round, pressed: s.pressed, sold: s.sold, you, detector: detectorResult(round, delaySteps) }
    return { ...s, phase: 'result', since: now, at: last(s), outcomes: [...s.outcomes, outcome] }
  }

  function tick(s: State, now: number): State {
    const passed = now - s.since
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
    if (s.phase !== 'start' && now - s.since < TOO_SOON) return s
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

  return { next, roundOf, games }
}

export type Rules = ReturnType<typeof rules>

/** Price between two steps, so that the movement is continuous. */
export function priceAt(r: Round, at: number): number {
  const i = Math.min(r.price.length - 1, Math.floor(at))
  const a = r.price[i]!
  const b = r.price[Math.min(r.price.length - 1, i + 1)]!
  return a + (b - a) * (at - i)
}

export type Verdict = 'never' | 'top' | 'same' | 'won' | 'lost'

export function verdict(o: Outcome): Verdict {
  if (o.sold === null) return 'never'
  if (Math.abs(o.you - 1) < 0.02) return 'same'
  if (o.you < 1) return 'lost'
  return o.you >= 0.9 * Math.max(...o.round.price) ? 'top' : 'won'
}

export const total = (outcomes: Outcome[], who: 'you' | 'detector') =>
  outcomes.reduce((sum, o) => sum + o[who], 0)
