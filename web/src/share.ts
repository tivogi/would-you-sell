/** A picture of the result, drawn here. Nothing is uploaded. */
import { COLOURS, css, heat, mix, width } from './heat.ts'
import { STAKE } from './rounds.ts'
import { WORDS, money, type Language } from './words.ts'

const W = 1200
const H = 630
const EDGE = 64

export interface Score { you: number; detector: number; put: number; language: Language }

/** Canvas only knows these widths by name. */
const NAMES: [number, CanvasFontStretch][] = [
  [50, 'ultra-condensed'], [62.5, 'extra-condensed'], [75, 'condensed'], [87.5, 'semi-condensed'],
  [100, 'normal'], [112.5, 'semi-expanded'], [125, 'expanded'], [150, 'extra-expanded'],
]
const named = (w: number) => NAMES.reduce((a, b) => (Math.abs(b[0] - w) < Math.abs(a[0] - w) ? b : a))[1]

export function draw(canvas: HTMLCanvasElement, { you, detector, put, language }: Score) {
  const w = WORDS[language]
  canvas.width = W
  canvas.height = H
  const pen = canvas.getContext('2d')!
  const warm = heat(you / put, you / put)
  pen.fillStyle = css(mix(COLOURS.ice, warm, 0.55))
  pen.fillRect(0, 0, W, H)
  pen.fillStyle = css(COLOURS.ink)
  pen.textBaseline = 'alphabetic'
  const line = (text: string, y: number, size: number) => {
    pen.font = `700 ${size}px "Schibsted Grotesk Variable", sans-serif`
    pen.fillText(text, EDGE, y)
  }
  const figure = (value: number, y: number, size: number) => {
    pen.font = `800 ${size}px "Anybody Variable", sans-serif`
    pen.fontStretch = named(width(value / put))
    const text = money(value * STAKE, language)
    const long = pen.measureText(text).width
    const k = Math.min(1, (W - 2 * EDGE) / long)
    pen.save()
    pen.translate(EDGE, y)
    pen.scale(k, 1)
    pen.fillText(text, 0, 0)
    pen.restore()
    pen.fontStretch = 'normal'
  }
  line(w.title, 92, 40)
  line(w.you, 170, 30)
  figure(you, 344, 214)
  line(w.detector, 418, 30)
  figure(detector, 556, 168)
}

/** True when the result was copied and saved, because this browser has no share sheet. */
export async function share(score: Score): Promise<boolean> {
  await document.fonts.ready
  const canvas = document.createElement('canvas')
  draw(canvas, score)
  const blob = await new Promise<Blob>((done) => canvas.toBlob((b) => done(b!), 'image/png'))
  const w = WORDS[score.language]
  const text = w.shareText(money(score.you * STAKE, score.language), money(score.detector * STAKE, score.language))
  const file = new File([blob], 'would-you-sell.png', { type: 'image/png' })
  const url = location.origin + location.pathname
  if (navigator.canShare?.({ files: [file] })) {
    await navigator.share({ files: [file], text: `${text} ${url}` }).catch(() => undefined)
    return false
  }
  const link = document.createElement('a')
  link.href = URL.createObjectURL(blob)
  link.download = file.name
  link.click()
  setTimeout(() => URL.revokeObjectURL(link.href), 10_000)
  await navigator.clipboard?.writeText(`${text} ${url}`).catch(() => undefined)
  return true
}
