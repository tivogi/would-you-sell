/**
 * The picture for links and the moving one for the README, taken from the real game.
 * `node e2e/film.ts`, after a build. It needs ffmpeg.
 */
import { spawnSync } from 'node:child_process'
import { mkdirSync, rmSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { chromium, type Page } from 'playwright-core'
import { preview } from 'vite'

const PORT = 5193
const here = (path: string) => fileURLToPath(new URL(path, import.meta.url))
const frames = here('./out/film/')
rmSync(frames, { recursive: true, force: true })
mkdirSync(frames, { recursive: true })

const server = await preview({ root: here('..'), preview: { port: PORT } })
const browser = await chromium.launch({ executablePath: process.env.CHROMIUM || undefined, args: ['--disable-gpu'] })

async function open(width: number, height: number) {
  const page = await browser.newPage({ viewport: { width, height } })
  await page.clock.install({ time: new Date('2026-01-01T12:00:00Z') })
  await page.clock.pauseAt(new Date('2026-01-01T12:00:01Z'))
  await page.goto(`http://localhost:${PORT}/?l=en`)
  await page.evaluate(() => document.fonts.ready)
  return page
}

/** The fifth coin is the wildest of the first game. It stops when the coin has been asked for. */
async function fifth(page: Page) {
  const act = page.locator('.act')
  for (let turn = 0; turn < 4; turn++) {
    await act.click()
    await page.clock.runFor(10_000)
    await act.click()
    await page.clock.runFor(2500)
    await act.click()
    await page.clock.runFor(1000)
  }
  await act.click()
  return act
}

// The title over the pump that plays behind it, just after its top.
const cover = await open(1200, 630)
await cover.addStyleTag({ content: 'header { visibility: hidden } .lead { display: none }' })
await cover.evaluate(() => dispatchEvent(new Event('resize'))) // the chart takes the room the words left
await cover.clock.runFor(8000)
await cover.screenshot({ path: here('../public/share.png') })
await cover.close()

const page = await open(960, 600)
const act = await fifth(page)
let n = 0
const film = async (count: number, ms: number) => {
  for (let i = 0; i < count; i++) {
    if (ms) await page.clock.runFor(ms)
    await page.screenshot({ path: `${frames}${String(n++).padStart(4, '0')}.png` })
  }
}
// Everything at the speed it had, eight pictures a second.
await film(40, 125) // the order travels while the price climbs
await film(46, 125) // yours: up, down to nothing, up again
await act.click()
await film(8, 125) // the honest second
await film(28, 125) // and how it goes on without you
await act.click()
await film(8, 125)
await film(24, 0)
await browser.close()
await server.close()

const palette = '[0]split[a][b];[a]palettegen=max_colors=96:stats_mode=diff[p];[b][p]paletteuse=dither=none'
const made = spawnSync('ffmpeg', ['-y', '-v', 'error', '-framerate', '8', '-i', `${frames}%04d.png`,
  '-filter_complex', palette, here('../../docs/img/round.gif')], { stdio: 'inherit' })
process.exit(made.status ?? 1)
