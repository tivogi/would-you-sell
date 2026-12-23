/** One picture of every state, to be looked at. `node e2e/pictures.ts [es|en]`, after a build. */
import { mkdirSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { chromium } from 'playwright-core'
import { preview } from 'vite'

const PORT = 5192
const language = process.argv[2] ?? 'es'
const out = fileURLToPath(new URL('./out/', import.meta.url))
mkdirSync(out, { recursive: true })
const SIZES = { desk: [1440, 900], tablet: [768, 1024], phone: [390, 844], turned: [844, 390], small: [320, 568] } as const

const server = await preview({ root: fileURLToPath(new URL('..', import.meta.url)), preview: { port: PORT } })
const browser = await chromium.launch({ executablePath: process.env.CHROMIUM || undefined })
await Promise.all(Object.entries(SIZES).map(async ([name, [width, height]]) => {
  const page = await browser.newPage({ viewport: { width, height } })
  await page.clock.install({ time: new Date('2026-01-01T12:00:00Z') })
  await page.goto(`http://localhost:${PORT}/?l=${language}`)
  await page.evaluate(() => document.fonts.ready)
  let n = 0
  const shot = async (ms: number) => {
    await page.clock.runFor(ms)
    await page.screenshot({ path: `${out}${name}-${++n}.png`, fullPage: false })
  }
  const act = page.locator('.act')
  await shot(1100) // 1 the title at its widest
  await shot(12_000) // 2 the title at rest
  const round = async (seconds: number, look: boolean) => {
    await act.click()
    if (look) await shot(seconds * 1000)
    else await page.clock.runFor(seconds * 1000)
    await act.click()
    if (look) await shot(400)
    else await page.clock.runFor(400)
    if (look) await shot(1200)
    else await page.clock.runFor(1200)
    await page.clock.runFor(2500)
    if (look) await shot(500)
    await act.click()
    if (look) await shot(1200)
    else await page.clock.runFor(1200)
  }
  await round(9, true) // 3 live, 4 selling, 5 sold, 6 the rest, 7 result
  await round(40, false)
  await round(20, false)
  await round(30, false)
  await round(72, true) // 8 to 12, the wildest
  await act.click()
  await shot(1200) // 13 total
  await page.screenshot({ path: `${out}${name}-full.png`, fullPage: true })
  await page.locator('.lesson .link').click()
  await shot(500) // 14 about
  await page.close()
}))
await browser.close()
await server.close()
process.exit()
