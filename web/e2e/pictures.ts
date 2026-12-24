/**
 * One picture of every state, to be looked at. `node e2e/pictures.ts [es|en] [WxH[@200] ...]`, after a build.
 * `@200` is a browser with its letters set to twice the size.
 */
import { mkdirSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { chromium } from 'playwright-core'
import { preview } from 'vite'

const PORT = 5192
const [language = 'es', ...asked] = process.argv.slice(2)
const out = fileURLToPath(new URL('./out/', import.meta.url))
mkdirSync(out, { recursive: true })
const sizes = asked.length ? asked : ['1440x900', '768x1024', '390x844', '844x390', '667x375', '320x568']

const server = await preview({ root: fileURLToPath(new URL('..', import.meta.url)), preview: { port: PORT } })
const browser = await chromium.launch({ executablePath: process.env.CHROMIUM || undefined, args: ['--disable-gpu'] })
await Promise.all(sizes.map(async (size) => {
  const [screen, letters] = size.split('@')
  const [width, height] = screen!.split('x').map(Number) as [number, number]
  const page = await browser.newPage({ viewport: { width, height } })
  await page.clock.install({ time: new Date('2026-01-01T12:00:00Z') })
  if (letters) {
    const session = await page.context().newCDPSession(page)
    await session.send('Page.setFontSizes', { fontSizes: { standard: (16 * Number(letters)) / 100 } })
  }
  await page.goto(`http://localhost:${PORT}/?l=${language}`)
  await page.evaluate(() => document.fonts.ready)
  const shot = async (name: string, fullPage = false) => {
    await page.screenshot({ path: `${out}${size}-${language}-${name}.png`, fullPage })
  }
  const act = page.locator('.act')
  const run = (ms: number) => page.clock.runFor(ms)
  /** `look` names the pictures of this round, or nothing. `null` seconds never sells. */
  const round = async (seconds: number | null, look?: string) => {
    await act.click()
    await run(3200)
    if (look) await shot(`${look}-1buying`)
    await run(1800)
    if (seconds === null) {
      for (let i = 0; i < 13; i++) await run(10_000)
    } else {
      await run(seconds * 1000)
      if (look) await shot(`${look}-2live`)
      await act.click()
      await run(400)
      if (look) await shot(`${look}-3selling`)
      await run(3000)
      if (look) await shot(`${look}-4after`)
      await act.click()
    }
    await run(1200)
    if (look) await shot(`${look}-5result`)
  }
  await run(7000)
  await shot('0start')
  await run(8000)
  await shot('0start-rest')
  await round(24, 'a')
  await round(5)
  await round(40)
  await round(null, 'b')
  await round(5.5, 'c')
  await act.click()
  await run(1200)
  await shot('d-total')
  if (!letters) await shot('d-total-full', true) // the whole page is taken with letters of the usual size
  await page.locator('.lesson .link').click()
  await run(500)
  await shot('e-about')
  await page.close()
}))
await browser.close()
await server.close()
process.exit()
