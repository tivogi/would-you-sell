/**
 * The built page in a real browser, with the clock in our hands: a whole game, the honest second,
 * the detector, the languages, and the promise that nothing is sent anywhere.
 * `npm run e2e`, after `npm run build`.
 */
import { strict as assert } from 'node:assert'
import { readFileSync } from 'node:fs'
import { chromium, type Browser, type BrowserContextOptions, type Page } from 'playwright-core'
import { preview } from 'vite'
import { detectorResult, type Document } from '../src/rounds.ts'

const PORT = 5191
const HOME = `http://localhost:${PORT}/`
const doc = JSON.parse(readFileSync(new URL('../public/rounds.json', import.meta.url), 'utf8')) as Document
const say = (v: number) => '$' + Math.round(v * 100).toLocaleString('en-US')

interface Visit { page: Page; asked: string[]; errors: string[] }

async function visit(browser: Browser, query = '?l=en', options: BrowserContextOptions = {}): Promise<Visit> {
  const context = await browser.newContext({ viewport: { width: 1280, height: 720 }, ...options })
  const page = await context.newPage()
  await page.clock.install({ time: new Date('2026-01-01T12:00:00Z') })
  const asked: string[] = []
  const errors: string[] = []
  context.on('request', (r) => { if (!/^(blob|data):/.test(r.url()) && !r.url().startsWith(HOME)) asked.push(r.url()) })
  page.on('pageerror', (e) => errors.push(String(e)))
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()) })
  await page.goto(HOME + query)
  await page.waitForSelector('.game')
  return { page, asked, errors }
}

const phase = (page: Page) => page.locator('.game').getAttribute('data-phase')
const act = (page: Page) => page.locator('.act')
const amounts = async (page: Page, where: string) => (await page.locator(`${where} .figure`).allInnerTexts()).map((t) => t.replace(/\s/g, ''))

/** Buys, waits, sells, and stops at the result. Returns the amounts on screen. */
async function play(page: Page, seconds: number): Promise<string[]> {
  await act(page).click()
  await page.clock.runFor(seconds * 1000)
  await act(page).click()
  assert.equal(await phase(page), 'selling')
  assert.equal(await act(page).getAttribute('aria-disabled'), 'true')
  await page.clock.runFor(2200)
  assert.equal(await phase(page), 'after')
  await act(page).click()
  await page.clock.runFor(1000)
  assert.equal(await phase(page), 'result')
  return amounts(page, '.three')
}

const checks: Record<string, (browser: Browser) => Promise<string>> = {
  async 'a whole game adds up to the published prices'(browser) {
    const { page, asked, errors } = await visit(browser)
    let you = 0
    let detector = 0
    for (let turn = 0; turn < 5; turn++) {
      const r = doc.rounds[turn]!
      const [mine, theirs, peak] = await play(page, 6 + turn)
      const near = r.price.slice(4 * (6 + turn), 4 * (6 + turn) + 9).map(say)
      assert.ok(near.includes(mine!), `${r.id}: ${mine} is not one of ${near}`)
      assert.equal(theirs, say(detectorResult(r, doc.delaySteps)))
      assert.equal(peak, say(Math.max(...r.price)))
      const text = await page.locator('.story').innerText()
      assert.ok(text.includes(r.coin) && text.includes(r.kind === 'pump' ? 'It was a scam' : 'not a known scam'), text)
      you += r.price.find((p, i) => i >= 4 * (6 + turn) && say(p) === mine)!
      detector += detectorResult(r, doc.delaySteps)
    }
    await act(page).click()
    await page.clock.runFor(1000)
    const [mine, theirs] = await amounts(page, '.pair')
    assert.ok(Math.abs(Number(mine!.replace(/\D/g, '')) - you * 100) <= 3, `${mine} against ${you * 100}`)
    assert.equal(theirs, say(detector))
    assert.equal(await page.locator('tbody tr').count(), 5)
    await act(page).click()
    await page.clock.runFor(1000)
    assert.equal(await phase(page), 'live')
    assert.deepEqual([asked, errors], [[], []])
    return `you ${mine}, detector ${theirs}`
  },

  async 'the second tap on Buy does not sell, and never selling ends the round'(browser) {
    const { page, errors } = await visit(browser)
    await act(page).dblclick()
    await page.clock.runFor(300)
    assert.equal(await phase(page), 'live')
    for (let i = 0; i < 13; i++) await page.clock.runFor(10_000)
    assert.equal(await phase(page), 'result')
    assert.match(await page.locator('h1').innerText(), /never sold/)
    assert.deepEqual(errors, [])
    return 'held for two minutes'
  },

  async 'the keyboard is enough, and the focus never gets lost'(browser) {
    const { page, errors } = await visit(browser)
    await act(page).focus()
    await page.keyboard.press('Enter')
    await page.clock.runFor(5000)
    assert.match(await page.locator('.unseen').innerText(), /^\$/)
    await page.keyboard.press('Space')
    await page.clock.runFor(2500)
    await page.keyboard.press('Enter')
    await page.clock.runFor(1000)
    assert.equal(await phase(page), 'result')
    assert.ok(await act(page).evaluate((b) => b === document.activeElement))
    assert.deepEqual(errors, [])
    return 'ok'
  },

  async 'the detector shows when it sells'(browser) {
    const turn = doc.rounds.slice(0, 5).findIndex((r) => r.detector.action === 'sold')
    if (turn < 0) return 'it never sells in this game'
    const { page } = await visit(browser)
    for (let t = 0; t < turn; t++) await play(page, 3)
    await act(page).click()
    const { detector, price } = doc.rounds[turn]!
    assert.ok(detector.action === 'sold')
    await page.clock.runFor((detector.index + doc.delaySteps) * doc.stepMs + 1500)
    const note = await page.locator('.note').innerText()
    assert.ok(note.includes(say(price[detector.index + doc.delaySteps]!)), note)
    return note
  },

  async 'without the file, the page says so and tries again'(browser) {
    const page = await browser.newPage()
    let broken = true
    await page.route('**/rounds.json', (r) => (broken ? r.abort() : r.continue()))
    await page.goto(`${HOME}?l=es`)
    await page.getByText('No pudimos traer las monedas').waitFor()
    broken = false
    await page.getByRole('button', { name: 'Probar otra vez' }).click()
    await page.waitForSelector('.game')
    return 'recovered'
  },

  async 'nothing overflows, in both languages and on seven screens'(browser) {
    const sizes = [[1440, 900], [1024, 768], [768, 1024], [390, 844], [360, 740], [320, 568], [844, 390]] as const
    const wrong: string[] = []
    await Promise.all(sizes.map(async ([width, height]) => {
      for (const l of ['es', 'en']) {
        const { page } = await visit(browser, `?l=${l}`, { viewport: { width, height } })
        const look = async (name: string) => {
          const found = await page.evaluate(() => {
            const wide = document.documentElement.scrollWidth > innerWidth + 1
            const act = document.querySelector('.act')!.getBoundingClientRect().top
            const words = document.querySelector('.words')!.getBoundingClientRect().bottom
            const phase = document.querySelector('.game')!.getAttribute('data-phase')
            const clipped = [...document.querySelectorAll('.figure, .headline')].some((n) => n.getBoundingClientRect().right > innerWidth + 1)
            const button = document.querySelector('.act')!
            const cut = button.scrollWidth > button.clientWidth + 1
            return { wide, clipped, cut, hidden: phase !== 'total' && words > act }
          })
          for (const [what, is] of Object.entries(found)) if (is) wrong.push(`${width}x${height} ${l} ${name}: ${what}`)
        }
        await page.clock.runFor(900)
        await look('start, at its widest')
        await act(page).click()
        await page.clock.runFor(9000)
        await look('live')
        await act(page).click()
        await page.clock.runFor(500)
        await look('selling')
        await page.clock.runFor(1500)
        await look('after')
        await act(page).click()
        await page.clock.runFor(1000)
        await look('result')
        for (let turn = 1; turn < 5; turn++) {
          await play(page, turn === 4 ? 74 : 3)
          await look(`result ${turn + 1}`)
        }
        await act(page).click()
        await page.clock.runFor(1000)
        await look('total')
        await page.context().close()
      }
    }))
    assert.deepEqual(wrong, [])
    return `${sizes.length} screens`
  },
}

const server = await preview({ root: new URL('..', import.meta.url).pathname.replace(/^\/(\w:)/, '$1'), preview: { port: PORT, strictPort: true } })
const browser = await chromium.launch({ executablePath: process.env.CHROMIUM || undefined })
const failed = (await Promise.all(Object.entries(checks).map(async ([name, check]) => {
  try {
    console.log(`ok   ${name}: ${await check(browser)}`)
    return false
  } catch (error) {
    console.log(`FAIL ${name}\n${error instanceof Error ? error.message : error}`)
    return true
  }
}))).filter(Boolean).length
await browser.close()
await server.close()
process.exit(failed ? 1 : 0)
