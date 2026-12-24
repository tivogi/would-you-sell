/** A picture of the result, drawn here. Nothing is uploaded. */
import type { Outcome } from './game.ts'
import { COLOURS, css, heat, mix, width, type Rgb } from './heat.ts'
import { STAKE, later } from './rounds.ts'
import { shape } from './stage.ts'
import { WORDS, money, type Language } from './words.ts'

const W = 1200
const H = 630
const EDGE = 60
const TEXT = '"Schibsted Grotesk Variable", sans-serif'

export interface Score { outcomes: Outcome[]; you: number; detector: number; never: number; language: Language }
export type Sent = 'shared' | 'copied' | 'saved' | 'cancelled' | 'failed'

/** Canvas only knows these widths by name. */
const NAMES: [number, CanvasFontStretch][] = [
  [50, 'ultra-condensed'], [62.5, 'extra-condensed'], [75, 'condensed'], [87.5, 'semi-condensed'],
  [100, 'normal'], [112.5, 'semi-expanded'], [125, 'expanded'], [150, 'extra-expanded'],
]
const named = (w: number) => NAMES.reduce((a, b) => (Math.abs(b[0] - w) < Math.abs(a[0] - w) ? b : a))[1]

/** The sentence and the amount above; below, the five coins as they went and where you left each. */
export function draw(canvas: HTMLCanvasElement, { outcomes, you, detector, never, language }: Score) {
  const w = WORDS[language]
  const say = (v: number) => money(v * STAKE, language)
  canvas.width = W
  canvas.height = H
  const pen = canvas.getContext('2d')!
  const put = outcomes.length
  const sky = mix(COLOURS.ice, heat(you / put, you / put), 0.5)
  pen.fillStyle = css(sky)
  pen.fillRect(0, 0, W, H)

  const base = H - 74
  const tall = 190
  const each = W / put
  outcomes.forEach((o, i) => coin(pen, o, i * each, each, base, tall, sky, language))
  pen.fillStyle = css(COLOURS.ink)
  pen.fillRect(0, base, W, H - base)

  const line = (text: string, x: number, y: number, size: number, weight = 700, colour: Rgb = COLOURS.ink) => {
    pen.fillStyle = css(colour)
    pen.font = `${weight} ${size}px ${TEXT}`
    pen.fillText(text, x, y)
  }
  line(w.card.put, EDGE, 84, 34)
  pen.font = '800 212px "Anybody Variable", sans-serif'
  pen.fontStretch = named(width(you / put) + 26)
  pen.fillText(say(you), EDGE - 6, 262)
  pen.fontStretch = 'normal'
  line(w.card.others(say(detector), say(never)), EDGE, 318, 30, 600)
  line(w.title, EDGE, H - 25, 34, 700, COLOURS.ice)
  shape(pen, 'you', W - EDGE - measure(pen, w.card.sold) - 26, H - 36, 9, '')
  line(w.card.sold, W - EDGE - measure(pen, w.card.sold), H - 27, 26, 600, COLOURS.ice)
}

function measure(pen: CanvasRenderingContext2D, text: string) {
  pen.font = `600 26px ${TEXT}`
  pen.fillStyle = css(COLOURS.ice)
  return pen.measureText(text).width
}

function coin(pen: CanvasRenderingContext2D, o: Outcome, left: number, wide: number, base: number, tall: number, sky: Rgb, l: Language) {
  const path = [...o.round.climb, ...o.round.price]
  const top = Math.max(1.5, ...path)
  const lead = o.round.climb.length
  const x = (i: number) => left + (i / (path.length - 1)) * wide
  const y = (v: number) => base - (v / top) * tall
  pen.beginPath()
  pen.moveTo(x(0), base)
  path.forEach((v, i) => pen.lineTo(x(i), y(v)))
  pen.lineTo(x(path.length - 1), base)
  pen.closePath()
  const best = Math.max(...o.round.price)
  pen.fillStyle = css(mix(sky, heat(best, best), 0.85))
  pen.fill()
  pen.beginPath()
  path.forEach((v, i) => (i ? pen.lineTo(x(i), y(v)) : pen.moveTo(x(i), y(v))))
  pen.strokeStyle = css(COLOURS.ink)
  pen.lineWidth = 3
  pen.lineJoin = 'round'
  pen.stroke()
  pen.fillStyle = css(COLOURS.ink)
  const at = o.sold === null ? path.length - 1 : lead + o.sold
  shape(pen, 'you', Math.min(x(at), left + wide - 14), y(path[at]!), 11, '')
  pen.font = `700 24px ${TEXT}`
  const amount = money((o.sold === null ? later(o.round) : o.you) * STAKE, l)
  pen.fillText(amount, left + (left ? 18 : EDGE), base - 18)
}

const REFUSED = new Set(['AbortError', 'NotAllowedError'])

export async function share(score: Score): Promise<Sent> {
  try {
    await document.fonts.ready
    const canvas = document.createElement('canvas')
    draw(canvas, score)
    const blob = await new Promise<Blob>((done, fail) => canvas.toBlob((b) => (b ? done(b) : fail(new Error('no picture'))), 'image/png'))
    const w = WORDS[score.language]
    const text = w.shareText(money(score.you * STAKE, score.language), money(score.detector * STAKE, score.language))
    const file = new File([blob], 'would-you-sell.png', { type: 'image/png' })
    const said = `${text} ${location.origin + location.pathname}`
    if (navigator.canShare?.({ files: [file] })) {
      try {
        await navigator.share({ files: [file], text: said })
        return 'shared'
      } catch (error) {
        if (error instanceof DOMException && REFUSED.has(error.name)) return 'cancelled'
        // This browser promised to share and could not: the picture is saved instead.
      }
    }
    const link = document.createElement('a')
    link.href = URL.createObjectURL(blob)
    link.download = file.name
    link.click()
    setTimeout(() => URL.revokeObjectURL(link.href), 10_000)
    return await navigator.clipboard.writeText(said).then(() => 'copied' as const, () => 'saved' as const)
  } catch {
    return 'failed'
  }
}
