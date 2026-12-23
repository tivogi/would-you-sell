import { useEffect, useLayoutEffect, useRef, useState, type CSSProperties } from 'react'
import { About } from './About.tsx'
import { FASTER, priceAt, type Event, type Phase, type State } from './game.ts'
import { After, Live, Result, Start, Total } from './screens.tsx'
import { PER_GAME, detectorSale, type Document } from './rounds.ts'
import { Stage, type Scene } from './stage.ts'
import { still, useFrames } from './Stretch.tsx'
import { useGame } from './useGame.ts'
import { WORDS, money, type Language } from './words.ts'

export function Game({ doc, language, onLanguage }: {
  doc: Document
  language: Language
  onLanguage: (l: Language) => void
}) {
  const { view, now, time, send, round } = useGame(doc)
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
  const last = doc.opening.price.length - 1
  const opening = () => (still.matches ? last : Math.min(last, (time() * FASTER) / doc.stepMs))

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
    if (s.phase === 'start') return { price: doc.opening.price, at: opening(), whole: true, yours: null, marks: [] }
    const { price } = r
    const marks: Scene['marks'] = []
    const sale = detectorSale(r, doc.delaySteps)
    if (sale !== null) marks.push({ kind: 'detector', at: sale })
    if (s.phase === 'result') marks.push({ kind: 'peak', at: price.indexOf(Math.max(...price)) })
    if (s.pressed !== null) marks.push({ kind: 'pressed', at: s.pressed })
    if (s.sold !== null) marks.push({ kind: 'you', at: s.sold })
    return { price, at: s.at, whole: s.phase === 'result', yours: s.sold, marks }
  }

  const button: Record<Phase, [string, Event['type']]> = {
    start: [w.buy, 'buy'],
    live: [w.sell, 'sell'],
    selling: [w.selling, 'sell'],
    after: [w.skip, 'skip'],
    result: view.turn === PER_GAME - 1 ? [w.finish, 'finish'] : [w.next, 'buy'],
    total: [w.again, 'buy'],
  }
  const [label, event] = button[phase]
  const live = () => priceAt(r, now().at)
  const shared = { doc, language, w }

  return (
    <div className="game" data-phase={phase}>
      <canvas ref={canvas} aria-hidden="true" />
      <header>
        <p>{phase !== 'start' && phase !== 'total' && w.turn(view.turn + 1, PER_GAME)}</p>
        <div role="group" aria-label={w.language}>
          {(['es', 'en'] as const).map((l) => (
            <button key={l} lang={l} aria-pressed={l === language} onClick={() => onLanguage(l)}>
              {l === 'es' ? 'Español' : 'English'}
            </button>
          ))}
        </div>
      </header>
      <main>
        <div className="words" ref={words}>
          {phase === 'start' && <Start {...shared} price={() => priceAt(doc.opening, opening())} onAbout={() => setAbout(true)} />}
          {(phase === 'live' || phase === 'selling') && <Live {...shared} state={view} round={r} price={live} />}
          {phase === 'after' && <After {...shared} state={view} round={r} price={live} />}
          {phase === 'result' && <Result {...shared} outcome={view.outcomes.at(-1)!} />}
          {phase === 'total' && <Total {...shared} outcomes={view.outcomes} onAbout={() => setAbout(true)} />}
        </div>
      </main>
      <button
        ref={act}
        className="act"
        aria-disabled={phase === 'selling'}
        onClick={() => send(event)}
        style={{ '--letters': label.length > 12 ? label.length * 0.84 : label.length } as CSSProperties}
      >
        {label}
      </button>
      <p className="unseen" role="status">{spoken(view)}</p>
      {about && <About {...shared} onClose={() => setAbout(false)} />}
    </div>
  )

  /** For people who listen: the price every five seconds, and whatever changes the game. */
  function spoken(s: State): string {
    if (s.phase === 'selling') return w.pressed(money(r.price[s.pressed!]! * 100, language))
    if (s.phase !== 'live') return ''
    const sale = detectorSale(r, doc.delaySteps)
    const every = 5000 / doc.stepMs
    const heard = Math.floor(s.at / every) * every
    const rang = sale !== null && s.at >= sale && s.at < sale + every
    return rang ? w.rang(money(r.price[sale]! * 100, language)) : money(r.price[heard]! * 100, language)
  }
}
