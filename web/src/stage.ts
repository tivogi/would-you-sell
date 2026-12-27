/** Draws the heat behind the figures. It reads the game and never changes it. */
import { EDGE, FLAG, LONGEST, left, rows, wrap, type Caption } from './captions.ts'
import { Glide } from './glide.ts'
import { COLOURS, css, heat, mix, type Rgb } from './heat.ts'
import { priceAt } from './game.ts'
import { SECOND, later, scores, type Round } from './rounds.ts'

/** `live` leaves room for what has not happened. `two` shows the two minutes, `all` the fifteen. */
export type View = 'live' | 'two' | 'all'

export interface Scene {
  round: Round
  /** Steps shown so far, with decimals. Below zero, before the purchase; after the last, the thirteen minutes. */
  at: number
  view: View
  /** The view in which it will rest, so that the captions find their place once. */
  rests: View
  /** The round is over: its highest and lowest prices are known, and its colour is that of your result. */
  over: boolean
  /** What came after this step no longer belonged to you. */
  yours: number | null
  marks: { kind: Mark; at: number }[]
  captions: Caption[]
  /** The detector raises the alarm from this score on. */
  threshold: number
  /** Pixels taken by the words above and by the button below. */
  top: number
  bottom: number
  /** What you paid, for wide screens and for narrow ones, and the end of the two minutes. Nobody pays in the opening. */
  words: { paid: [string, string] | null; two: string; alarm: { long: string; short: string } }
}
export type Mark = 'pressed' | 'you' | 'detector' | 'peak'

const { ice, ink } = COLOURS
const paint = (c: Rgb) => ({ r: c[0], g: c[1], b: c[2] })
const LETTERS = '"Schibsted Grotesk Variable", sans-serif'
const PLAYED = 0.7 // share of the width for the two minutes, when the other thirteen are shown too
const FOOT = 30 // pixels under the lowest point, for the times
const EACH = 1.22 // height of a line of text, for the size of its letters
const APART = 0.12 // and what separates two captions
const PEAK = 28 // pixels between the highest point and its caption, for the mark
const LINE = 60 // the line never gets less than this. Captions leave, the oldest first, to respect it
const NARROW = 700 // a screen under this gets the short captions
const LANE = [52, 96] as const // pixels for the suspicion of the detector, under the price
const STEP = 10 // and between it and the button, which has the same colour
const ENOUGH = 170 // and with less room than this for the whole chart, there is no lane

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
    this.frame = new Glide({ high: 1.25, low: 0.9, span: 120, played: 1, top: 0, room: 0, foot: 0, lane: 0 }, calm ? 0 : 350)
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
    const { pen, wide, tall } = this
    const { climb, price, rest } = s.round
    const lead = climb.length
    const last = price.length - 1
    const at = Math.min(last + rest.length, s.at)
    const all = s.view === 'all'
    const here = priceAt(s.round, at)
    const past = [...climb, ...price, ...rest]
    const seen = s.over ? past : past.slice(0, lead + Math.floor(at) + 1)
    const highest = Math.max(...seen, here)
    const size = (wide < NARROW ? 15 : Math.max(15, Math.min(20, 14.5 + wide / 300, 9 + tall / 80))) * this.large
    pen.font = `650 ${size}px ${LETTERS}`
    const floor = tall - s.bottom
    const whole = floor - s.top
    const strip = whole < ENOUGH * this.large ? 0 : Math.max(LANE[0], Math.min(LANE[1], whole * 0.2)) * this.large
    const notes = this.arrange(s, size, whole - strip)
    const footed = all && whole - strip > 150
    const frame = this.frame.towards({
      high: Math.max(1.12, highest * 1.04),
      low: Math.min(0.92, Math.min(...seen, here) * 0.94),
      span: lead + (s.view === 'live' ? Math.max(lead, Math.min(last, at) * 1.38) : last),
      played: all ? PLAYED : 1,
      top: s.top,
      room: notes.room,
      foot: footed ? FOOT * this.large : 0,
      lane: strip,
    }, time)
    const mine = s.yours === null ? later(s.round) : price[s.yours]!
    const { r, g, b } = this.colour.towards(paint(s.over ? heat(mine, 1) : heat(here, highest)), time)
    const warm: Rgb = [r, g, b]
    const sky = mix(ice, warm, 0.4)
    pen.fillStyle = css(sky)
    pen.fillRect(0, 0, wide, tall)

    // In the opening the words of the page wait for the chart to make room. Afterwards they change at once,
    // and the chart never stands behind them.
    const texts = s.words.paid ? Math.max(frame.top, s.top) : frame.top
    const top = texts + frame.room
    const edge = wide * frame.played
    const x = (i: number) => {
      const two = ((Math.min(i, last) + lead) / frame.span) * edge
      return i <= last ? two : two + ((i - last) / rest.length) * (wide - two)
    }
    const low = Math.log(frame.low)
    const high = Math.log(Math.max(frame.high, here)) // a sudden jump does not leave the chart
    const bed = floor - frame.lane // the price ends here, and the lane begins
    const ground = bed - frame.foot
    const y = (v: number) => ground - ((Math.log(v) - low) / (high - low)) * (ground - top)
    const spot = (i: number): [number, number] => [x(i), y(priceAt(s.round, i))]
    const points = (from: number, to: number): [number, number][] => {
      const out = [spot(from)]
      for (let i = Math.floor(from) + 1; i < to; i++) out.push(spot(i))
      out.push(spot(to))
      return out
    }
    const fill = (from: number, to: number, colour: Rgb) => {
      if (to <= from) return
      const line = points(from, to)
      const shape = trace(line)
      shape.lineTo(line.at(-1)![0], bed)
      shape.lineTo(line[0]![0], bed)
      shape.closePath()
      pen.fillStyle = css(colour)
      pen.fill(shape)
    }
    // Before your purchase and after your sale it is paler: it was never yours.
    const pale = mix(sky, warm, 0.35)
    const sold = s.yours === null ? at : Math.min(s.yours, at)
    fill(-lead, Math.min(0, at), pale)
    fill(0, sold, warm)
    fill(Math.max(0, sold), at, pale)

    if (s.words.paid) {
      // Under this line, money is being lost.
      pen.strokeStyle = css(mix(sky, ink, 0.55))
      pen.lineWidth = 1.5
      pen.setLineDash([2, 7])
      pen.beginPath()
      pen.moveTo(x(Math.min(0, at)), y(1))
      pen.lineTo(wide, y(1))
      pen.stroke()
      pen.setLineDash([])
    }

    pen.strokeStyle = css(ink)
    pen.lineJoin = 'round'
    pen.lineWidth = 2.5
    pen.stroke(trace(points(-lead, Math.min(at, last))))
    if (at > last) {
      pen.lineWidth = 1.75
      pen.stroke(trace(points(last, at)))
    }

    /** With a border of the colour behind it, because the line may pass under the words. */
    const write = (text: string, tx: number, ty: number, align: CanvasTextAlign, behind: Rgb) => {
      pen.textAlign = align
      pen.strokeStyle = css(behind)
      pen.lineWidth = 6
      pen.strokeText(text, tx, ty)
      pen.fillStyle = css(ink)
      pen.fillText(text, tx, ty)
    }
    if (s.words.paid) {
      // Written on the side of its line where the price is not.
      const paid = s.words.paid[wide < NARROW ? 1 : 0]
      const clear = x(at) < wide - EDGE - pen.measureText(paid).width - 12
      const above = clear || here < 1
      if (clear || Math.abs(y(here) - y(1)) > size * 2)
        write(paid, wide - EDGE, above ? y(1) - size * 0.55 : y(1) + size * 1.25, 'right', above ? sky : s.yours === null ? warm : pale)
    }
    if (all && at >= last) {
      const [tx, ty] = spot(last)
      pen.fillStyle = css(ink)
      pen.fillRect(tx - 0.75, ty, 1.5, bed - ty)
      if (footed) write(s.words.two, tx - 8, bed - 9, 'right', s.yours === null ? warm : pale)
    }

    const rang = s.marks.find((m) => m.kind === 'detector')?.at ?? null
    if (strip) {
      // What the detector thinks, one bar per second, on the same clock as the price above.
      const base = floor - STEP
      const tall = Math.max(0, frame.lane - STEP - 9)
      const line = base - s.threshold * tall
      for (const { at: known, score } of scores(s.round, at)) {
        const from = Math.max(0, x(known - SECOND))
        const broad = x(known) - from
        pen.fillStyle = css(score >= s.threshold ? ink : mix(sky, ink, 0.42))
        pen.fillRect(from, base - score * tall, broad - (broad > 4 ? 1 : 0), score * tall)
      }
      pen.fillStyle = css(ink)
      pen.fillRect(0, base, wide, 1.5)
      pen.strokeStyle = css(ink)
      pen.lineWidth = 1.5
      pen.setLineDash([2, 5])
      pen.beginPath()
      pen.moveTo(0, line)
      pen.lineTo(wide, line)
      pen.stroke()
      pen.setLineDash([])
      const letters = Math.min(size, (base - line) * 0.6)
      pen.font = `650 ${letters}px ${LETTERS}`
      // Where nothing has happened yet, or nobody was watching any more. The narrowest room is that of the end of a round.
      const free = Math.min(wide - x(Math.min(at, last)), wide * 0.25) - EDGE - 14
      const text = [s.words.alarm.long, s.words.alarm.short].find((t) => pen.measureText(t).width <= (all || s.view === 'two' ? wide * 0.3 : free))
      if (text) write(text, wide - EDGE, line + letters * 1.2, 'right', sky)
      pen.font = `650 ${size}px ${LETTERS}`
    }

    // Poles first and texts afterwards, so that no pole ever crosses a word.
    const shown = notes.placed.filter((n) => (n.from ?? n.at) <= at)
    pen.fillStyle = css(ink)
    for (const n of shown) {
      const [px, py] = spot(n.at)
      const beside = left({ x: px, wide: n.wide }, wide) >= px + FLAG
      const from = texts + n.y + (beside ? 3 : n.lines.length * size * EACH + 3)
      const to = py - (n.at === notes.peak ? PEAK : 10)
      if (n.at === rang) pen.fillRect(Math.max(0, Math.min(px, wide - 2) - 2), from, 4, (strip ? floor - STEP : py) - from) // from its words to the bar that rang
      else if (to > from) pen.fillRect(Math.min(px, wide - 2) - 0.75, from, 1.5, to - from)
    }
    for (const m of s.marks) if (m.at <= at) this.mark(m.kind, x(m.at), Math.min(spot(m.at)[1], bed - 12))
    if (s.over && s.yours === null && at === last + rest.length) shape(pen, 'you', wide - 11, y(here), 9, css(ice))
    for (const n of shown) {
      const from = left({ x: x(n.at), wide: n.wide }, wide)
      n.lines.forEach((text, i) => write(text, from, texts + n.y + size * (1 + i * EACH), 'left', sky))
    }

    if (at < last || (s.over && at < last + rest.length)) {
      // Now is an edge. Nothing is painted to its right, because nothing has happened there.
      pen.fillStyle = css(ink)
      pen.fillRect(x(at) - 1.5, y(here), 3, (strip ? floor - STEP : floor) - y(here))
      disc(pen, x(at), y(here), 8)
    }
  }

  /** Lines, width and height of every caption. The rows are those of the view in which it will rest. */
  private arrange(s: Scene, size: number, tall: number) {
    const { pen, wide } = this
    const { climb, price, rest } = s.round
    const last = price.length - 1
    const peak = s.marks.find((m) => m.kind === 'peak')?.at ?? null
    const full = climb.length + (s.rests === 'live' ? last * 1.38 : last)
    const two = (s.rests === 'all' ? PLAYED : 1) * wide
    const x = (i: number) =>
      i <= last ? ((i + climb.length) / full) * two : two + ((i - last) / rest.length) * (wide - two)
    const measure = (t: string) => pen.measureText(t).width
    const longest = Math.min(wide - 2 * EDGE, size * LONGEST)
    const room = tall - LINE * this.large // whoever was told first leaves first
    const since = (c: Caption) => c.from ?? c.at
    const told = s.captions.filter((c) => s.over || since(c) <= s.at).sort((a, b) => since(a) - since(b))
    // The opening keeps a place for its last words from the start, if there is one.
    for (let first = s.words.paid ? 0 : -1; ; first++) {
      const kept = first < 0 ? s.captions : told.slice(first).sort((a, b) => a.at - b.at)
      const texts = kept.map((c) => {
        const lines = wrap(wide < NARROW ? c.short : c.long, longest, measure)
        return { at: c.at, from: c.from, x: x(c.at), lines, wide: Math.max(...lines.map(measure)) }
      })
      const row = rows(texts, wide)
      const heights = Array.from({ length: Math.max(-1, ...row) + 1 }, (_, i) =>
        Math.max(...texts.filter((_, j) => row[j] === i).map((t) => t.lines.length * size * EACH)) + size * APART)
      const above = (i: number) => heights.slice(0, i).reduce((sum, h) => sum + h, 0)
      const total = above(heights.length) + (heights.length ? (peak === null ? 14 : PEAK + 4) : 0)
      if (total <= room || !kept.length)
        return { peak, room: Math.max(total, peak === null ? 0 : PEAK), placed: texts.map((t, i) => ({ ...t, y: above(row[i]!) })) }
    }
  }

  private mark(kind: Mark, x: number, y: number) {
    const { pen, wide } = this
    x = Math.max(12, Math.min(wide - 12, x))
    pen.fillStyle = css(ink)
    pen.strokeStyle = css(ink)
    pen.lineWidth = 3
    // The peak stands above the line and points at it, where your own mark cannot cover it.
    if (kind === 'peak') shape(pen, kind, x, y - 19, 8, css(ice))
    else shape(pen, kind, x, y, kind === 'detector' ? 12 : 10, css(ice))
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
