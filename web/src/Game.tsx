import { useEffect, useLayoutEffect, useRef, useState, type CSSProperties } from 'react'
import { About } from './About.tsx'
import { FASTER, priceAt, type Event, type Phase, type State } from './game.ts'
import { After, Buying, Live, Result, Start, Total } from './screens.tsx'
import { PER_GAME, STAKE, detectorSale, type Document } from './rounds.ts'
import { Stage, type Scene } from './stage.ts'
import { still, useFrames } from './Stretch.tsx'
import { useGame } from './useGame.ts'
import { WORDS, letters, money, type Language } from './words.ts'

const PLAYING = new Set<Phase>(['buying', 'live', 'selling', 'after'])

export function Game({ doc, language, onLanguage }: {
  doc: Document
  language: Language
  onLanguage: (l: Language) => void
}) {
  const { view, now, time, send, round, games } = useGame(doc)
  const [about, setAbout] = useState(false)
  const w = WORDS[language]
  const r = round(view)
  const phase = view.phase

  const canvas = useRef<HTMLCanvasElement>(null)
  const words = useRef<HTMLDivElement>(null)
  const act = useRef<HTMLButtonElement>(null)
  const stage = useRef<Stage>(null)
  const room = useRef({ top: 0, bottom: 0 })

  // Behind the title, the opening pump goes by once, as fast as the end of a round.
  const first = -doc.opening.climb.length
  const last = doc.opening.price.length - 1
  const opening = () => (still.matches ? last : Math.min(last, first + (time() * FASTER) / doc.stepMs))

  const measure = () => {
    room.current = {
      top: words.current!.getBoundingClientRect().bottom + Math.min(28, innerHeight * 0.03),
      bottom: act.current!.offsetHeight,
    }
  }
  useEffect(() => {
    const s = (stage.current = new Stage(canvas.current!, still.matches))
    const fit = () => {
      s.resize()
      measure()
    }
    fit()
    addEventListener('resize', fit)
    document.fonts.ready.then(fit)
    return () => removeEventListener('resize', fit)
  }, [])
  useLayoutEffect(measure)
  useLayoutEffect(() => {
    scrollTo(0, 0) // it answers with a promise in new browsers, and an effect must not return one
  }, [phase])

  useFrames(() => {
    if (phase !== 'total') stage.current?.draw({ ...scene(now()), ...room.current })
  })

  function scene(s: State): Omit<Scene, 'top' | 'bottom'> {
    const written = { money: (p: number) => money(p * STAKE, language), two: w.chart.two, fifteen: w.chart.fifteen }
    if (s.phase === 'start') return { round: doc.opening, at: opening(), span: 'two', yours: null, marks: [], words: written }
    const marks: Scene['marks'] = []
    const sale = detectorSale(r, doc.delaySteps)
    if (sale !== null) marks.push({ kind: 'detector', at: sale })
    if (s.phase === 'result') marks.push({ kind: 'peak', at: r.price.indexOf(Math.max(...r.price)) })
    if (s.pressed !== null) marks.push({ kind: 'pressed', at: s.pressed })
    if (s.sold !== null) marks.push({ kind: 'you', at: s.sold })
    return { round: r, at: s.at, span: s.phase === 'result' ? 'all' : 'live', yours: s.sold, marks, words: written }
  }

  const button: Record<Phase, [string, Event['type'] | null]> = {
    start: [w.buy, 'buy'],
    buying: [w.buying, null],
    live: [w.sell, 'sell'],
    selling: [w.selling, null],
    after: [w.skip, 'skip'],
    result: view.turn === PER_GAME - 1 ? [w.finish, 'finish'] : [w.next, 'buy'],
    total: [(view.game + 1) % games === 0 ? w.restart : w.again, 'buy'],
  }
  const [label, event] = button[phase]
  const live = () => priceAt(r, now().at)
  const shared = { doc, language, w }

  return (
    <div className="game" data-phase={phase}>
      <canvas ref={canvas} aria-hidden="true" />
      <div className="words" ref={words}>
        <header>
          <p>{phase !== 'start' && phase !== 'total' && w.turn(view.turn + 1, PER_GAME)}</p>
          <div role="group" aria-label={w.language}>
            {(['es', 'en'] as const).map((l) => (
              <button key={l} lang={l} aria-pressed={l === language} onClick={() => {
                onLanguage(l)
                if (PLAYING.has(phase)) act.current!.focus() // so that Space still sells
              }}>
                {l === 'es' ? 'Español' : 'English'}
              </button>
            ))}
          </div>
        </header>
        <main>
          {phase === 'start' && <Start {...shared} price={() => priceAt(doc.opening, opening())} onAbout={() => setAbout(true)} />}
          {phase === 'buying' && <Buying {...shared} state={view} round={r} price={live} />}
          {(phase === 'live' || phase === 'selling') && <Live {...shared} state={view} round={r} price={live} />}
          {phase === 'after' && <After {...shared} state={view} round={r} price={live} />}
          {phase === 'result' && <Result {...shared} outcome={view.outcomes.at(-1)!} />}
          {phase === 'total' && <Total {...shared} outcomes={view.outcomes} onAbout={() => setAbout(true)} />}
        </main>
      </div>
      <button
        ref={act}
        className="act"
        aria-disabled={event === null}
        onKeyDown={(e) => e.repeat && e.preventDefault()} // a key held down does not play the game alone
        onClick={() => event && send(event)}
        style={{ '--letters': letters(label) } as CSSProperties}
      >
        {label}
      </button>
      <p className="unseen" role="status">{spoken(view)}</p>
      {about && <About {...shared} onClose={() => setAbout(false)} />}
    </div>
  )

  /** For people who listen: the price every five seconds, and whatever changes the game. */
  function spoken(s: State): string {
    const say = (step: number) => money(r.price[step]! * STAKE, language)
    if (s.phase === 'buying') return w.buying
    if (s.phase === 'selling') return w.pressed(say(s.pressed!))
    if (s.phase !== 'live') return ''
    const sale = detectorSale(r, doc.delaySteps)
    const every = 5000 / doc.stepMs
    const heard = Math.floor(s.at / every) * every
    if (heard === 0) return `${say(0)}. ${r.detector.action === 'skipped' ? w.beside.stayed : w.beside.in}`
    const rang = sale !== null && s.at >= sale && s.at < sale + every
    return rang ? w.beside.sold(say(sale), Math.round((sale * doc.stepMs) / 1000)) : say(heard)
  }
}
