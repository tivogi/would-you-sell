import { useCallback, useMemo, useRef, useState } from 'react'
import { START, rules, type Event, type Rules, type Saved, type State } from './game.ts'
import type { Document } from './rounds.ts'
import { useFrames } from './Stretch.tsx'

const LONGEST = 250 // ms. A page that was hidden does not wake up with the round over
const KEPT = 'would-you-sell' // in this tab, until it is closed

/** A reload goes on from the last coin. Storage may be off or hold something else: then, from the start. */
function kept(play: Rules): State {
  try {
    const found = sessionStorage.getItem(KEPT)
    return found ? play.restore(JSON.parse(found) as Saved) : START
  } catch {
    return START
  }
}
function keep(play: Rules, s: State) {
  try {
    sessionStorage.setItem(KEPT, JSON.stringify(play.save(s)))
  } catch {
    // Without storage the game is the same. It only forgets on reload.
  }
}

/**
 * Runs the game on a clock that stops with the page. The exact state is in `now()`, for whoever
 * draws every frame; React only hears about a new phase or a new price.
 */
export function useGame(doc: Document) {
  const play = useMemo(() => rules(doc), [doc])
  const [view, setView] = useState<State>(() => kept(play))
  const exact = useRef<State>(view)
  const clock = useRef({ time: 0, seen: performance.now() })

  const apply = useCallback((type: Event['type']) => {
    const before = exact.current
    const after = play.next(before, { type, now: clock.current.time })
    exact.current = after
    if (after.phase !== before.phase && !['live', 'selling', 'after'].includes(after.phase)) keep(play, after)
    const step = (s: State) => Math.floor(s.at)
    if (after !== before && (type !== 'tick' || after.phase !== before.phase || step(after) !== step(before))) setView(after)
  }, [play])

  useFrames(() => {
    const time = performance.now()
    clock.current.time += Math.min(LONGEST, time - clock.current.seen)
    clock.current.seen = time
    apply('tick')
  })

  return { view, now: () => exact.current, time: () => clock.current.time, send: apply, round: play.roundOf, games: play.games }
}
