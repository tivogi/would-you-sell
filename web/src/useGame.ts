import { useCallback, useMemo, useRef, useState } from 'react'
import { START, rules, type Event, type State } from './game.ts'
import type { Document } from './rounds.ts'
import { useFrames } from './Stretch.tsx'

const LONGEST = 250 // ms. A page that was hidden does not wake up with the round over

/**
 * Runs the game on a clock that stops with the page. The exact state is in `now()`, for whoever
 * draws every frame; React only hears about a new phase or a new price.
 */
export function useGame(doc: Document) {
  const play = useMemo(() => rules(doc), [doc])
  const exact = useRef<State>(START)
  const clock = useRef({ time: 0, seen: performance.now() })
  const [view, setView] = useState<State>(START)

  const apply = useCallback((type: Event['type']) => {
    const before = exact.current
    const after = play.next(before, { type, now: clock.current.time })
    exact.current = after
    const step = (s: State) => Math.floor(s.at)
    if (after !== before && (type !== 'tick' || after.phase !== before.phase || step(after) !== step(before))) setView(after)
  }, [play])

  useFrames(() => {
    const time = performance.now()
    clock.current.time += Math.min(LONGEST, time - clock.current.seen)
    clock.current.seen = time
    apply('tick')
  })

  return { view, now: () => exact.current, time: () => clock.current.time, send: apply, round: play.roundOf }
}
