/**
 * The built page on a local port and a browser to look at it. `PORT` and `DIST` choose another port,
 * or a build kept somewhere else; `CHROMIUM`, the browser.
 */
import { fileURLToPath } from 'node:url'
import { chromium, type Page } from 'playwright-core'
import { preview } from 'vite'

export const here = (path: string) => fileURLToPath(new URL(path, import.meta.url))
const PORT = Number(process.env.PORT ?? 5191)
export const HOME = `http://localhost:${PORT}/`

export async function serve() {
  const server = await preview({ root: here('..'), build: { outDir: process.env.DIST ?? 'dist' }, preview: { port: PORT, strictPort: true } })
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM || undefined, args: ['--disable-gpu'] })
  const close = async () => {
    await browser.close()
    await server.close()
  }
  return { browser, close }
}

/** The clock of the page is ours and paused: a slow computer must not let a second go by between two pictures. */
export async function freeze(page: Page) {
  await page.clock.install({ time: new Date('2026-01-01T12:00:00Z') })
  await page.clock.pauseAt(new Date('2026-01-01T12:00:01Z'))
}
