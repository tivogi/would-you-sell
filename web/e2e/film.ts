/**
 * A visit from the opening to the first result, as somebody would see it in a video without sound.
 *
 * `node e2e/film.ts` makes the picture for links and the moving one for the README. It needs ffmpeg.
 * `node e2e/film.ts es 390x844 ...` only leaves one picture per second in e2e/out/film, to read the
 * story as a stranger would.
 */
import { spawnSync } from 'node:child_process'
import { mkdirSync, rmSync } from 'node:fs'
import type { Page } from 'playwright-core'
import { HOME, freeze, here, serve } from './serve.ts'

const [language = 'en', ...sizes] = process.argv.slice(2)
const { browser, close } = await serve()

async function open(width: number, height: number) {
  const page = await browser.newPage({ viewport: { width, height } })
  await freeze(page)
  await page.goto(`${HOME}?l=${language}`)
  await page.evaluate(() => document.fonts.ready)
  await page.evaluate(() => dispatchEvent(new Event('resize')))
  return page
}

/** Everything at the speed it has. The player sells on the way up and sees what came after. */
async function visit(page: Page, folder: string, fps: number) {
  const frames = here(`./out/film/${folder}/`)
  rmSync(frames, { recursive: true, force: true })
  mkdirSync(frames, { recursive: true })
  const act = page.locator('.act')
  let n = 0
  const film = async (seconds: number) => {
    for (let i = 0; i < seconds * fps; i++) {
      await page.clock.runFor(1000 / fps)
      await page.screenshot({ path: `${frames}${String(n++).padStart(4, '0')}.png` })
    }
  }
  await film(12) // what a scam looks like, and what there is to do
  await act.click()
  await film(5) // the order travels while the price climbs
  await film(10) // yours
  await act.click()
  await film(1) // the honest second
  await film(4) // how it goes on without you
  await act.click()
  await film(11) // the round again, explained
  return frames
}

if (sizes.length) {
  await Promise.all(sizes.map(async (size) => {
    const [width, height] = size.split('x').map(Number) as [number, number]
    await visit(await open(width, height), `${size}-${language}`, 1)
  }))
  await close()
} else {
  // The title over the scam that goes by behind it, just after its top.
  const cover = await open(1200, 630)
  await cover.addStyleTag({ content: 'header { visibility: hidden } .lead { display: none }' })
  await cover.evaluate(() => dispatchEvent(new Event('resize'))) // the chart takes the room the words left
  await cover.clock.runFor(12_000)
  await cover.screenshot({ path: here('../public/share.png') })

  const frames = await visit(await open(960, 720), 'readme', 8)
  await close()
  const palette = '[0]split[a][b];[a]palettegen=max_colors=96:stats_mode=diff[p];[b][p]paletteuse=dither=none'
  const made = spawnSync('ffmpeg', ['-y', '-v', 'error', '-framerate', '8', '-i', `${frames}%04d.png`,
    '-filter_complex', palette, here('../../docs/img/round.gif')], { stdio: 'inherit' })
  process.exitCode = made.status ?? 1
}
