/**
 * The built page in a real browser, with the clock in our hands: a whole game, the honest second,
 * the detector, a reload, the languages, the accessibility rules of axe, and the promise that
 * nothing is sent anywhere.
 * `npm run e2e`, after `npm run build`. `node e2e/run.ts "the detector"` runs the checks whose name begins so.
 */
import { strict as assert } from 'node:assert'
import { readFileSync } from 'node:fs'
import axe from 'axe-core'
import type { Browser, BrowserContextOptions, Page } from 'playwright-core'
import { detectorResult, later, type Document } from '../src/rounds.ts'
import { HOME, freeze, serve } from './serve.ts'

const doc = JSON.parse(readFileSync(new URL('../public/rounds.json', import.meta.url), 'utf8')) as Document
const WAIT = doc.waitSteps * doc.stepMs // between pressing Buy and owning the coin
const say = (v: number) => '$' + Math.round(v * 100).toLocaleString('en-US')

interface Visit { page: Page; asked: string[]; errors: string[] }

async function visit(browser: Browser, query = '?l=en', options: BrowserContextOptions = {}): Promise<Visit> {
  const context = await browser.newContext({ viewport: { width: 1280, height: 720 }, ...options })
  const page = await context.newPage()
  await freeze(page)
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
  assert.equal(await phase(page), 'buying')
  assert.equal(await act(page).getAttribute('aria-disabled'), 'true')
  await page.clock.runFor(WAIT + seconds * 1000)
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
      const [mine, theirs, never] = await play(page, 6 + turn)
      const near = r.price.slice(4 * (6 + turn), 4 * (6 + turn) + 9).map(say)
      assert.ok(near.includes(mine!), `${r.id}: ${mine} is not one of ${near}`)
      assert.equal(theirs, say(detectorResult(r, doc.delaySteps)))
      assert.equal(never, say(later(r)))
      const text = `${await page.locator('h1').innerText()} ${await page.locator('.story').innerText()}`
      const told = r.kind === 'pump' ? ['It was a scam', 'a Telegram group told'] : ['rose on its own', 'nobody recorded']
      assert.ok([r.coin, ...told].every((t) => text.includes(t)), text)
      you += r.price.find((p, i) => i >= 4 * (6 + turn) && say(p) === mine)!
      detector += detectorResult(r, doc.delaySteps)
    }
    await act(page).click()
    await page.clock.runFor(1000)
    const [mine, theirs, never] = await amounts(page, '.three')
    assert.ok(Math.abs(Number(mine!.replace(/\D/g, '')) - you * 100) <= 3, `${mine} against ${you * 100}`)
    assert.equal(theirs, say(detector))
    assert.equal(never, say(doc.rounds.slice(0, 5).reduce((sum, r) => sum + later(r), 0)))
    assert.equal(await page.locator('tbody tr').count(), 5)
    await act(page).click()
    await page.clock.runFor(WAIT + 1000)
    assert.equal(await phase(page), 'live')
    assert.deepEqual([asked, errors], [[], []])
    return `you ${mine}, detector ${theirs}, never selling ${never}`
  },

  async 'the second tap on Buy does not sell, and whoever never sells gets what it was worth later'(browser) {
    const { page, errors } = await visit(browser)
    await act(page).dblclick()
    await page.clock.runFor(WAIT + 300)
    assert.equal(await phase(page), 'live')
    for (let i = 0; i < 13; i++) await page.clock.runFor(10_000)
    assert.equal(await phase(page), 'result')
    const [mine, , peak] = await amounts(page, '.three')
    assert.match(await page.locator('.three').innerText(), /never sold/)
    assert.equal(mine, say(later(doc.rounds[0]!)))
    assert.equal(peak, say(Math.max(...doc.rounds[0]!.price)))
    assert.deepEqual(errors, [])
    return `${mine} after fifteen minutes`
  },

  async 'a key held down does not play the game alone'(browser) {
    const { page } = await visit(browser)
    await act(page).focus()
    await page.keyboard.down('Enter')
    await page.clock.runFor(WAIT + 1000)
    for (let i = 0; i < 5; i++) await page.keyboard.down('Enter') // the browser marks these as repeated
    assert.equal(await phase(page), 'live')
    await page.keyboard.up('Enter')
    await page.keyboard.press('Enter')
    assert.equal(await phase(page), 'selling')
    return 'ok'
  },

  async 'a reload keeps the coins already played, and the address keeps the language'(browser) {
    const { page, errors } = await visit(browser)
    await play(page, 4)
    await act(page).click()
    await page.clock.runFor(WAIT + 2000)
    await page.getByRole('button', { name: 'Español' }).click()
    assert.ok(page.url().endsWith('?l=es'), page.url())
    assert.ok(await act(page).evaluate((b) => b === document.activeElement), 'Space no longer sells')
    await page.reload()
    await page.waitForSelector('.game')
    await page.clock.runFor(300)
    assert.equal(await page.title(), '¿Venderías a tiempo?')
    assert.equal(await phase(page), 'result')
    assert.match(await page.locator('header').innerText(), /Caso real 1 de 5/)
    assert.deepEqual(errors, [])
    return 'back at the last result, in Spanish'
  },

  async 'the keyboard is enough, and the focus never gets lost'(browser) {
    const { page, errors } = await visit(browser)
    await act(page).focus()
    await page.keyboard.press('Enter')
    await page.clock.runFor(WAIT + 5000)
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

  async 'the detector can be followed: it warns while your order travels, and sells after you bought'(browser) {
    const { page } = await visit(browser)
    const rival = async () => (await page.locator('.rival').innerText()).replace(/\s+/g, ' ')
    const first = doc.rounds[0]!.detector
    assert.ok(first.action === 'skipped')
    const warned = WAIT + first.index * doc.stepMs
    await act(page).click()
    await page.clock.runFor(warned - 400)
    assert.match(await rival(), /\$100 It is watching/)
    assert.equal(await page.locator('.rival[data-rang]').count(), 0)
    await page.clock.runFor(800)
    assert.match(await rival(), /\$100 Looks staged It warned and stays out\. [\d,]+ times the usual/)
    // A game in which it sells: the first ones are marked as played.
    const turn = doc.rounds.findIndex((r) => r.detector.action === 'sold')
    const game = Math.floor(turn / 5)
    const played = doc.rounds.slice(game * 5, turn).map((r) => ({ id: r.id, pressed: null, sold: null }))
    await page.evaluate((s) => sessionStorage.setItem('would-you-sell', s), JSON.stringify({ game, over: false, played }))
    await page.reload()
    await page.waitForSelector('.game')
    await page.clock.runFor(1000)
    await act(page).click()
    const { detector, price } = doc.rounds[turn]!
    assert.ok(detector.action === 'sold')
    await page.clock.runFor(WAIT + detector.index * doc.stepMs - 500)
    assert.match(await rival(), /It bought with you\. No warning yet\. Suspicion \d+ of 100\. It warns from 76/)
    await page.clock.runFor(doc.delaySteps * doc.stepMs + 1500)
    const said = await rival()
    assert.ok(said.includes(say(price[detector.index + doc.delaySteps]!)) && said.includes('warned and sold'), said)
    return said
  },

  async 'the opening ends by itself, a touch ends it before, and without motion it is over'(browser) {
    const one = await visit(browser)
    const lead = (page: Page) => page.locator('.lead').count()
    await one.page.clock.runFor(2000)
    assert.equal(await lead(one.page), 0)
    for (let i = 0; i < 8; i++) await one.page.clock.runFor(1000)
    assert.equal(await lead(one.page), 1)
    const two = await visit(browser)
    await two.page.clock.runFor(1000)
    await two.page.locator('h1').click()
    await two.page.clock.runFor(100)
    assert.equal(await lead(two.page), 1)
    const calm = await visit(browser, '?l=es', { reducedMotion: 'reduce' })
    await calm.page.clock.runFor(100)
    assert.equal(await lead(calm.page), 1)
    await play(calm.page, 5)
    assert.deepEqual([one.errors, two.errors, calm.errors], [[], [], []])
    return 'ok'
  },

  async 'axe finds nothing wrong in any state, in both languages'(browser) {
    const wrong: string[] = []
    let states = 0
    await Promise.all(['es', 'en'].flatMap((l) => [[1280, 800], [390, 844]].map(async ([width, height]) => {
      const { page } = await visit(browser, `?l=${l}`, { viewport: { width: width!, height: height! } })
      const look = async (name: string) => {
        // The policy of the page forbids foreign scripts, so it is evaluated instead of added.
        await page.evaluate(`{ const module = undefined; ${axe.source} }`)
        await page.evaluate(() => {
          const w = window as unknown as { axe: typeof import('axe-core'); found?: string[] }
          delete w.found
          void w.axe.run().then((r) => (w.found = r.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target).join(', ')}`)))
        })
        // It waits for timers of the page, and those only move with our clock.
        let found: string[] | undefined
        for (let i = 0; !found && i < 100; i++) {
          await page.clock.runFor(10)
          found = await page.evaluate(() => (window as unknown as { found?: string[] }).found)
        }
        assert.ok(found, `axe never answered on ${name}`)
        states++
        wrong.push(...found.map((f) => `${width} ${l} ${name}: ${f}`))
      }
      await page.clock.runFor(1000)
      await look('opening')
      for (let i = 0; i < 9; i++) await page.clock.runFor(1000)
      await look('start')
      await page.locator('.lead .link').click()
      await look('how it works')
      await page.locator('dialog .second').click()
      await act(page).click()
      await page.clock.runFor(2000)
      await look('buying')
      await page.clock.runFor(WAIT + 2000)
      await look('live')
      await act(page).click()
      await page.clock.runFor(2500)
      await look('after')
      await act(page).click()
      await page.clock.runFor(1000)
      await look('result')
      for (let turn = 1; turn < 5; turn++) await play(page, 3)
      await act(page).click()
      await page.clock.runFor(1000)
      await look('total')
    })))
    assert.deepEqual(wrong, [])
    return `${states} states`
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

  async 'nothing overflows, in both languages, on ten screens and with letters twice as large'(browser) {
    const sizes = [[1440, 900], [1366, 650], [1024, 768], [768, 1024], [390, 844], [360, 740], [320, 568], [844, 390], [667, 375], [640, 360]] as const
    const large = [[1440, 900], [768, 1024], [390, 844]] as const
    const wrong: string[] = []
    const all = [...sizes.map((s) => ({ s, letters: 100 })), ...large.map((s) => ({ s, letters: 200 }))]
    await Promise.all(all.flatMap((one) => ['es', 'en'].map((l) => ({ ...one, l }))).map(async ({ s: [width, height], letters, l }) => {
      const { page } = await visit(browser, `?l=${l}`, { viewport: { width, height } })
      // What a browser does when its letters are set to 32 px: 1em in a media query grows too.
      if (letters !== 100) {
        const session = await page.context().newCDPSession(page)
        await session.send('Page.setFontSizes', { fontSizes: { standard: 32, fixed: 26 } })
        await page.clock.runFor(100)
      }
      const look = async (name: string) => {
        const found = await page.evaluate((large) => {
          // The stamp falls again and is measured where it starts, which is where it takes the most room.
          const eye = document.querySelector<HTMLElement>('.eye')
          if (eye) {
            eye.style.animation = 'none'
            eye.getBoundingClientRect()
            eye.style.animation = ''
          }
          const moving = document.getAnimations()
          for (const m of moving) { m.pause(); m.currentTime = 0 }
          const wide = document.documentElement.scrollWidth > innerWidth + 1
          const act = document.querySelector('.act')!.getBoundingClientRect().top
          const words = document.querySelector('.words')!.getBoundingClientRect().bottom
          const phase = document.querySelector('.game')!.getAttribute('data-phase')
          // With large letters the words may be longer than the screen, if they can be reached.
          const scrolls = large && document.documentElement.scrollHeight - innerHeight >= words - act - 1
          const clipped = [...document.querySelectorAll('.figure, .headline')].some((n) => n.getBoundingClientRect().right > innerWidth + 1)
          const button = document.querySelector('.act')!
          const cut = button.scrollWidth > button.clientWidth + 1
          const heading = document.querySelector('.rival h2')
          const spilt = !!heading && heading.scrollWidth > heading.clientWidth + 1
          for (const m of moving) m.finish()
          return { wide, clipped, cut, spilt, hidden: phase !== 'total' && words > act && !scrolls }
        }, letters !== 100)
        for (const [what, is] of Object.entries(found)) if (is) wrong.push(`${width}x${height} at ${letters}% ${l} ${name}: ${what}`)
      }
      await page.clock.runFor(5500)
      await look('opening, at its widest')
      for (let i = 0; i < 5; i++) await page.clock.runFor(1000)
      await look('start')
      await act(page).click()
      await page.clock.runFor(3000)
      await look('buying')
      await page.clock.runFor(WAIT + 6000)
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
        await play(page, turn === 4 ? 5.5 : 3)
        await look(`result ${turn + 1}`)
      }
      await act(page).click()
      await page.clock.runFor(1000)
      await look('total')
      await page.context().close()
    }))
    assert.deepEqual(wrong, [])
    return `${all.length} screens`
  },
}

const { browser, close } = await serve()
const only = process.argv[2] ?? ''
const failed = (await Promise.all(Object.entries(checks).filter(([name]) => name.startsWith(only)).map(async ([name, check]) => {
  try {
    console.log(`ok   ${name}: ${await check(browser)}`)
    return false
  } catch (error) {
    console.log(`FAIL ${name}\n${error instanceof Error ? error.message : error}`)
    return true
  }
}))).filter(Boolean).length
await close()
process.exit(failed ? 1 : 0)
