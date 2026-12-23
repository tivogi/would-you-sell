import { useLayoutEffect, useRef, type ReactNode } from 'react'
import { Glide } from './glide.ts'
import { STAKE } from './rounds.ts'
import { NARROW, REST, WIDE, width } from './heat.ts'
import { money, type Language } from './words.ts'

export const still = matchMedia('(prefers-reduced-motion: reduce)')

/** Runs `step` on every frame while the component is on screen. */
export function useFrames(step: () => void) {
  const latest = useRef(step)
  useLayoutEffect(() => {
    latest.current = step
  })
  // A layout effect, so that it stops in the same instant the element leaves the page.
  useLayoutEffect(() => {
    let frame = 0
    const loop = () => {
      latest.current()
      frame = requestAnimationFrame(loop)
    }
    loop()
    return () => cancelAnimationFrame(frame)
  }, [])
}

/** Letters measured before their font arrived have to be measured again. */
let fonts = 0
document.fonts.addEventListener('loadingdone', () => fonts++)

/**
 * Letters that get wider with the price. Their height never changes, so the width reads as pressure.
 * They never grow past the box that holds them.
 */
function useStretch(price: () => number, before?: (node: HTMLElement, value: number) => boolean) {
  const box = useRef<HTMLElement>(null)
  const inner = useRef({ letters: new Glide({ width: REST }, still.matches ? 0 : 260), widest: WIDE, room: -1, fonts: -1 })
  useFrames(() => {
    const node = box.current!
    const mine = inner.current
    const value = price()
    const room = node.parentElement!.clientWidth
    if (before?.(node, value) || room !== mine.room || fonts !== mine.fonts) {
      mine.widest = fits(node, room)
      mine.room = room
      mine.fonts = fonts
    }
    const target = Math.min(mine.widest, width(value, mine.widest))
    const letters = mine.letters.towards({ width: target }, performance.now())
    node.style.fontStretch = `${letters.width.toFixed(1)}%`
  })
  return box
}

/** The widest letters that still leave the text inside its room. */
function fits(node: HTMLElement, room: number): number {
  const twin = node.cloneNode(true) as HTMLElement
  twin.classList.add('measure')
  node.parentElement!.append(twin)
  let low = NARROW
  let high = WIDE
  for (let i = 0; i < 7; i++) {
    const middle = (low + high) / 2
    twin.style.fontStretch = `${middle}%`
    if (twin.offsetWidth <= room) low = middle
    else high = middle
  }
  twin.style.fontStretch = `${WIDE}%`
  const all = twin.offsetWidth <= room
  twin.remove()
  return all ? WIDE : low
}

/** `price` sets the width; `price` times `stake` is the amount that is read. */
export function Money({ price, language, stake = STAKE }: {
  price: number | (() => number)
  language: Language
  stake?: number
}) {
  const said = useRef('')
  const box = useStretch(
    () => (typeof price === 'function' ? price() : price),
    (node, value) => {
      const text = money(value * stake, language)
      const longer = text.length !== said.current.length
      if (text !== said.current) node.lastElementChild!.textContent = text.slice(1)
      said.current = text
      return longer
    },
  )
  return (
    <span className="figure" ref={box}>
      <i>$</i>
      <b />
    </span>
  )
}

export function Headline({ price, children }: { price: () => number; children: ReactNode }) {
  const box = useStretch(price)
  return <span className="headline" ref={box}>{children}</span>
}
