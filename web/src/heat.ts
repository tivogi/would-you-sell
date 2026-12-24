/** Greed has a temperature: what a price looks like, in colour and in width. */
export type Rgb = [number, number, number]

const hex = (h: string): Rgb => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16)) as Rgb
export const COLOURS = {
  ice: hex('#dce7ea'),
  euphoria: hex('#ff6f91'),
  greed: hex('#ffb21a'),
  ash: hex('#a9b4ba'),
  ink: hex('#1f2a44'),
}

const clamp = (v: number) => Math.max(0, Math.min(1, v))
export const mix = (a: Rgb, b: Rgb, k: number) => a.map((v, i) => v + (b[i]! - v) * clamp(k)) as Rgb
export const css = (c: Rgb) => `rgb(${c.map(Math.round).join(' ')})`

/** Four times your money is as wide as it gets. */
const euphoria = (price: number) => clamp(Math.log(Math.max(price, 1)) / Math.log(4))
/** The colour hurries more than the letters, because most coins never double. */
const PINK = 1.3
const YELLOW = 2.2

/** Colour of a price, knowing how far it has already got. Losing money cools it down to ash. */
export function heat(price: number, peak: number): Rgb {
  const { ice, euphoria: pink, greed, ash } = COLOURS
  const hot = price < PINK
    ? mix(ice, pink, Math.log(Math.max(price, 1)) / Math.log(PINK))
    : mix(pink, greed, Math.log(price / PINK) / Math.log(YELLOW / PINK))
  const fallen = peak > 1.15 ? (1 - price / peak - 0.3) / 0.35 : 0
  return mix(hot, ash, Math.max(clamp(fallen), clamp((1 - price) / 0.12)))
}

export const NARROW = 50
export const REST = 64
export const WIDE = 150

/** Width of the letters, in percent. $100 rests at 64: there is room to shrink too. */
export function width(price: number, widest = WIDE): number {
  if (price < 1) return REST - (REST - NARROW) * clamp((1 - price) / 0.35)
  return REST + (widest - REST) * euphoria(price) ** 0.7
}
