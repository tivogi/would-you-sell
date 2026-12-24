/** Draws the heat behind the figures. It reads the game and never changes it. */
import { Glide } from './glide.ts'
import { COLOURS, css, heat, mix, type Rgb } from './heat.ts'
import { priceAt } from './game.ts'
import { later, type Round } from './rounds.ts'

export interface Scene {
  round: Round
  /** Steps shown so far, with decimals. Below zero, before the purchase. */
  at: number
  /** `live` leaves room for what has not happened. `two` shows the two minutes, `all` the fifteen. */
  span: 'live' | 'two' | 'all'
  /** What came after this step no longer belonged to you. */
  yours: number | null
  marks: { kind: Mark; at: number }[]
  /** Pixels taken by the words above and by the button below. */
  top: number
  bottom: number
  /** Amounts and times written on the chart. */
  words: { money: (price: number) => string; two: string; fifteen: (end: string) => string }
}
export type Mark = 'pressed' | 'you' | 'detector' | 'peak'

const { ice, ink } = COLOURS
const paint = (c: Rgb) => ({ r: c[0], g: c[1], b: c[2] })
const LETTERS = '"Schibsted Grotesk Variable", sans-serif'
const PLAYED = 0.7 // share of the width for the two minutes, when the other thirteen are shown too
const PEAK_ROOM = 46 // pixels above the highest point, for its mark and its amount
const FOOT = 30 // pixels under the lowest one, for the times
const CRAMPED = 130 // a chart lower than this carries marks and no words
const MARK_ROOM = 22 // pixels for the mark of the peak without its amount

export class Stage {
  private readonly pen: CanvasRenderingContext2D
  private readonly canvas: HTMLCanvasElement
  private readonly colour
  private readonly frame
  private wide = 0
  private tall = 0
  /** How much larger than usual the reader wants the letters, as far as the chart has room for them. */
  private large = 1

  constructor(canvas: HTMLCanvasElement, calm: boolean) {
    this.canvas = canvas
    this.pen = canvas.getContext('2d')!
    // With reduced motion the whole screen fades slowly instead of following every trade.
    this.colour = new Glide(paint(ice), calm ? 1400 : 260)
    this.frame = new Glide({ high: 1.25, low: 0.9, span: 60, played: 1, room: 0, foot: 0 }, calm ? 0 : 350)
  }

  resize() {
    const sharp = Math.min(devicePixelRatio || 1, 2)
    this.wide = innerWidth
    this.tall = innerHeight
    const wanted = parseFloat(getComputedStyle(document.documentElement).fontSize) / 16
    this.large = Math.min(wanted, Math.max(1, this.wide / 600))
    this.canvas.width = this.wide * sharp
    this.canvas.height = this.tall * sharp
    this.pen.setTransform(sharp, 0, 0, sharp, 0, 0)
  }

  draw(s: Scene) {
    const time = performance.now()
    const { pen, wide, tall, large: k } = this
    const { climb, price, rest } = s.round
    const lead = climb.length
    const last = price.length - 1
    const at = Math.min(last, s.at)
    const all = s.span === 'all'
    const here = priceAt(s.round, at)
    const end = later(s.round)
    const seen = [...climb, ...price].slice(0, s.span === 'live' ? lead + Math.floor(at) + 1 : undefined)
    if (all) seen.push(...rest)
    const highest = Math.max(...seen, here)
    const written = all && tall - s.bottom - s.top > CRAMPED * k
    const frame = this.frame.towards({
      high: Math.max(1.12, highest * (all ? 1 : 1.04)),
      low: Math.min(0.92, Math.min(...seen, here) * 0.94),
      span: lead + (s.span === 'live' ? Math.max(60, at * 1.38) : last),
      played: all ? PLAYED : 1,
      room: written ? PEAK_ROOM * k : all ? MARK_ROOM : 0,
      foot: written ? FOOT * k : 0,
    }, time)
    const mine = s.yours === null ? (all ? end : here) : price[s.yours]!
    const target = s.span === 'live' ? heat(here, highest) : heat(all ? mine : here, 1)
    const { r, g, b } = this.colour.towards(paint(target), time)
    const warm: Rgb = [r, g, b]
    const sky = mix(ice, warm, 0.4)
    pen.fillStyle = css(sky)
    pen.fillRect(0, 0, wide, tall)

    const floor = tall - s.bottom
    const top = s.top + frame.room
    const edge = wide * frame.played
    const x = (i: number) => ((i + lead) / frame.span) * edge
    const low = Math.log(frame.low)
    const high = Math.log(frame.high)
    const ground = floor - frame.foot
    const y = (v: number) => ground - ((Math.log(v) - low) / (high - low)) * (ground - top)
    /** Points of the line between two steps. The thirteen minutes that follow come after the last. */
    const points = (from: number, to: number): [number, number][] => {
      const out: [number, number][] = [[x(from), y(priceAt(s.round, from))]]
      for (let i = Math.floor(from) + 1; i < to; i++) out.push([x(i), y(priceAt(s.round, i))])
      out.push([x(to), y(priceAt(s.round, to))])
      return out
    }
    const after = (): [number, number][] => [
      [x(last), y(price[last]!)],
      ...rest.map((v, i): [number, number] => [x(last) + ((i + 1) / rest.length) * (wide - x(last)), y(v)]),
    ]
    const fill = (line: [number, number][], colour: Rgb) => {
      const shape = trace(line)
      shape.lineTo(line.at(-1)![0], floor)
      shape.lineTo(line[0]![0], floor)
      shape.closePath()
      pen.fillStyle = css(colour)
      pen.fill(shape)
    }
    // Before your purchase and after your sale it is paler: it was never yours.
    const pale = mix(sky, warm, 0.35)
    const sold = s.yours === null ? at : Math.min(s.yours, at)
    fill(points(-lead, Math.min(0, at)), pale)
    if (at > 0) fill(points(0, sold), warm)
    if (sold < at) fill(points(sold, at), pale)
    if (all) fill(after(), s.yours === null ? warm : pale)

    // What you paid. Under this line, money is being lost.
    pen.strokeStyle = css(mix(sky, ink, 0.55))
    pen.lineWidth = 1.5
    pen.setLineDash([2, 7])
    pen.beginPath()
    pen.moveTo(x(Math.min(0, at)), y(1))
    pen.lineTo(wide, y(1))
    pen.stroke()
    pen.setLineDash([])

    pen.strokeStyle = css(ink)
    pen.lineWidth = 2.5
    pen.lineJoin = 'round'
    pen.stroke(trace(points(-lead, at)))
    if (all) {
      pen.lineWidth = 1.75
      pen.stroke(trace(after()))
    }

    pen.fillStyle = css(ink)
    pen.font = `600 ${15 * k}px ${LETTERS}`
    /** With a border of the colour behind it, because the line may pass under the words. */
    const write = (text: string, tx: number, ty: number, align: CanvasTextAlign = 'right', behind = sky) => {
      pen.textAlign = align
      pen.strokeStyle = css(behind)
      pen.lineWidth = 6
      pen.strokeText(text, tx, ty)
      pen.fillText(text, tx, ty)
    }
    if (written) {
      // What you paid is written on the side of its line where the price did not end.
      const under = s.yours === null ? warm : pale
      write(s.words.money(1), wide - 12, end < 1 ? y(1) - 9 : y(1) + 20 * k, 'right', end < 1 ? sky : under)
      pen.fillRect(x(last) - 0.75, y(price[last]!), 1.5, floor - y(price[last]!))
      write(s.words.two, x(last) - 8, floor - 9, 'right', under)
      write(s.words.fifteen(s.words.money(end)), wide - 12, floor - 9, 'right', under)
    } else if (all) {
      // The amounts are in the words above.
    } else if (x(at) < wide - 70 || Math.abs(y(here) - y(1)) > 40) write(s.words.money(1), wide - 12, y(1) - 7)

    for (const m of s.marks) if (m.at <= at) this.mark(m.kind, x(m.at), y(priceAt(s.round, m.at)), s, written ? write : () => {})
    if (s.yours === null && all) shape(pen, 'you', wide - 11, y(end), 9, css(ice))
    if (at < last) {
      // Now is an edge. Nothing is painted to its right, because nothing has happened there.
      pen.fillStyle = css(ink)
      pen.fillRect(x(at) - 1.5, y(here), 3, floor - y(here))
      disc(pen, x(at), y(here), 8)
    }
  }

  private mark(kind: Mark, x: number, y: number, s: Scene, write: (t: string, x: number, y: number, a: CanvasTextAlign) => void) {
    const { pen, wide } = this
    x = Math.max(12, Math.min(wide - 12, x))
    pen.fillStyle = css(ink)
    pen.strokeStyle = css(ink)
    pen.lineWidth = 3
    if (kind !== 'peak') return shape(pen, kind, x, y, 10, css(ice))
    // Above the line and pointing at it, where your own mark cannot cover it.
    shape(pen, kind, x, y - 19, 8, css(ice))
    const side = x < 60 ? 'left' : x > wide - 60 ? 'right' : 'center'
    write(s.words.money(Math.max(...s.round.price)), side === 'left' ? 12 : side === 'right' ? wide - 12 : x, y - 32, side)
  }
}

/** The same four shapes stand next to the amounts, so the chart needs few words. */
export function shape(pen: CanvasRenderingContext2D, kind: Mark, x: number, y: number, r: number, paper: string) {
  pen.beginPath()
  if (kind === 'detector') pen.rect(x - r * 0.85, y - r * 0.85, r * 1.7, r * 1.7)
  else if (kind === 'peak') {
    pen.moveTo(x, y + r * 1.15)
    pen.lineTo(x + r * 1.1, y - r * 0.75)
    pen.lineTo(x - r * 1.1, y - r * 0.75)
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

function trace(line: [number, number][]): Path2D {
  const path = new Path2D()
  line.forEach(([x, y], i) => (i ? path.lineTo(x, y) : path.moveTo(x, y)))
  return path
}
