/** Draws the heat behind the figures. It reads the game and never changes it. */
import { Glide } from './glide.ts'
import { COLOURS, css, heat, mix, type Rgb } from './heat.ts'

export interface Scene {
  price: readonly number[]
  /** Steps shown so far, with decimals. */
  at: number
  /** The whole round is on screen, from edge to edge. */
  whole: boolean
  /** What came after this step no longer belonged to you. */
  yours: number | null
  marks: { kind: Mark; at: number }[]
  /** Pixels taken by the words above and by the button below. */
  top: number
  bottom: number
}
export type Mark = 'pressed' | 'you' | 'detector' | 'peak'

const { ice, ink } = COLOURS
const paint = (c: Rgb) => ({ r: c[0], g: c[1], b: c[2] })

export class Stage {
  private readonly pen: CanvasRenderingContext2D
  private readonly canvas: HTMLCanvasElement
  private readonly colour
  private readonly frame = new Glide({ high: 1.3, low: 0.9, span: 60 }, 350)
  private wide = 0
  private tall = 0

  constructor(canvas: HTMLCanvasElement, calm: boolean) {
    this.canvas = canvas
    this.pen = canvas.getContext('2d')!
    // With reduced motion the whole screen fades slowly instead of following every trade.
    this.colour = new Glide(paint(ice), calm ? 1400 : 260)
  }

  resize() {
    const sharp = Math.min(devicePixelRatio || 1, 2)
    this.wide = innerWidth
    this.tall = innerHeight
    this.canvas.width = this.wide * sharp
    this.canvas.height = this.tall * sharp
    this.pen.setTransform(sharp, 0, 0, sharp, 0, 0)
  }

  draw(s: Scene) {
    const time = performance.now()
    const { pen, wide, tall } = this
    const last = s.price.length - 1
    const at = Math.min(last, s.at)
    const now = Math.floor(at)
    const seen = s.price.slice(0, s.whole ? last + 1 : now + 1)
    const here = between(s.price, at)
    const highest = Math.max(...seen, here)
    const frame = this.frame.towards({
      high: Math.max(1.25, highest * 1.04),
      low: Math.min(0.92, Math.min(...seen, here) * 0.96),
      span: s.whole ? last : Math.max(60, at * 1.38),
    }, time)
    const target = heat(s.yours === null || !s.whole ? here : s.price[s.yours]!, s.whole ? 1 : highest)
    const { r, g, b } = this.colour.towards(paint(target), time)
    const warm: Rgb = [r, g, b]
    const sky = mix(ice, warm, 0.4)
    pen.fillStyle = css(sky)
    pen.fillRect(0, 0, wide, tall)

    const floor = tall - s.bottom
    const x = (i: number) => (i / frame.span) * wide
    const low = Math.log(frame.low)
    const high = Math.log(frame.high)
    const y = (v: number) => floor - ((Math.log(v) - low) / (high - low)) * (floor - s.top)

    const outline = (from: number, to: number) => {
      const path = new Path2D()
      path.moveTo(x(from), y(between(s.price, from)))
      for (let i = Math.floor(from) + 1; i <= to; i++) path.lineTo(x(i), y(s.price[i]!))
      path.lineTo(x(to), y(between(s.price, to)))
      return path
    }
    const fill = (from: number, to: number, colour: Rgb) => {
      const shape = outline(from, to)
      shape.lineTo(x(to), floor)
      shape.lineTo(x(from), floor)
      shape.closePath()
      pen.fillStyle = css(colour)
      pen.fill(shape)
    }
    // What came after your sale is paler: it was never yours.
    const mine = s.yours === null ? at : Math.min(s.yours, at)
    if (mine < at) fill(mine, at, mix(sky, warm, 0.35))
    fill(0, mine, warm)

    // What you paid. Under this line, money is being lost.
    pen.strokeStyle = css(mix(sky, ink, 0.55))
    pen.lineWidth = 1.5
    pen.setLineDash([2, 7])
    pen.beginPath()
    pen.moveTo(0, y(1))
    pen.lineTo(wide, y(1))
    pen.stroke()
    pen.setLineDash([])
    pen.fillStyle = css(ink)
    pen.font = '600 15px "Schibsted Grotesk Variable", sans-serif'
    pen.textAlign = 'right'
    // Not where the price itself is passing.
    if (x(at) < wide - 70 || Math.abs(y(here) - y(1)) > 40) pen.fillText('$100', wide - 12, y(1) - 7)

    pen.strokeStyle = css(ink)
    pen.lineWidth = 2.5
    pen.lineJoin = 'round'
    pen.stroke(outline(0, at))

    for (const m of s.marks) if (m.at <= at) this.mark(m.kind, x(m.at), y(between(s.price, m.at)))
    if (at < last) {
      // Now is an edge. Nothing is painted to its right, because nothing has happened there.
      pen.fillStyle = css(ink)
      pen.fillRect(x(at) - 1.5, y(here), 3, floor - y(here))
      disc(pen, x(at), y(here), 8)
    }
  }

  private mark(kind: Mark, x: number, y: number) {
    const { pen, wide } = this
    x = Math.max(12, Math.min(wide - 12, x))
    pen.fillStyle = css(ink)
    pen.strokeStyle = css(ink)
    pen.lineWidth = 3
    shape(pen, kind, x, y, 10, css(ice))
  }
}

/** The same four shapes stand next to the amounts, so the chart needs no words. */
export function shape(pen: CanvasRenderingContext2D, kind: Mark, x: number, y: number, r: number, paper: string) {
  pen.beginPath()
  if (kind === 'detector') pen.rect(x - r * 0.85, y - r * 0.85, r * 1.7, r * 1.7)
  else if (kind === 'peak') {
    pen.moveTo(x, y - r * 1.15)
    pen.lineTo(x + r * 1.1, y + r * 0.75)
    pen.lineTo(x - r * 1.1, y + r * 0.75)
    pen.closePath()
  } else pen.arc(x, y, r, 0, 7)
  if (kind === 'pressed') {
    pen.fillStyle = paper
    pen.fill()
    pen.stroke()
  } else pen.fill()
}

function disc(pen: CanvasRenderingContext2D, x: number, y: number, r: number) {
  pen.beginPath()
  pen.arc(x, y, r, 0, 7)
  pen.fill()
}

const between = (price: readonly number[], at: number) => {
  const i = Math.min(price.length - 1, Math.floor(at))
  const a = price[i]!
  return a + (price[Math.min(price.length - 1, i + 1)]! - a) * (at - i)
}
