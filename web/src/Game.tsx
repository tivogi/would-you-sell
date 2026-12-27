import { useEffect, useLayoutEffect, useMemo, useRef, useState, type CSSProperties } from 'react'
import { About } from './About.tsx'
import { beats, moments, openingAt, openingOver, replayAt } from './captions.ts'
import { priceAt, rang, rival, type Event, type Phase, type State } from './game.ts'
import { After, Buying, Live, Result, Start, Total } from './screens.tsx'
import { PER_GAME, STAKE, detectorSale, type Document, type Round } from './rounds.ts'
import { Stage, type Scene } from './stage.ts'
import { still, useFrames } from './Stretch.tsx'
import { useGame } from './useGame.ts'
import { WORDS, letters, money, summary, verdict, type Language } from './words.ts'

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

  // Behind the title, a scam goes by once and says what it is.
  // Any touch takes it to its end, and only then come the words that say what there is to do.
  const [told, setTold] = useState(still.matches)
  const opening = () => openingAt(doc, told ? Infinity : time())
  const over = phase === 'result'
  const first = view.turn === 0 && view.game === 0
  const captions = useMemo(() => {
    if (phase === 'start') return beats(doc, w)
    const all = moments(r, doc, w, language, view.sold, over)
    return first || over ? all : all.map((c) => ({ ...c, long: c.short })) // the first coin is explained as it goes
  }, [doc, w, language, r, phase, view.sold, over, first])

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
    if (phase === 'start' && !told && openingOver(doc, time())) setTold(true)
    if (phase !== 'total') stage.current?.draw({ ...scene(now()), ...room.current })
  })

  function scene(s: State): Omit<Scene, 'top' | 'bottom'> {
    const shared: Pick<Scene, 'captions' | 'threshold' | 'words'> = {
      captions, threshold: doc.facts.detector.threshold,
      words: { paid: s.phase === 'start' ? null : [w.paid, money(STAKE, language)], two: w.two, alarm: w.alarm },
    }
    if (s.phase === 'start') {
      const at = opening()
      const done = at >= doc.opening.price.length - 1
      return { ...shared, round: doc.opening, at, view: done ? 'two' : 'live', rests: 'two', over: false, yours: null, marks: alarm(doc.opening) }
    }
    const marks: Scene['marks'] = [{ kind: 'you', at: 0 }, ...alarm(r)]
    if (over) marks.push({ kind: 'peak', at: r.price.indexOf(Math.max(...r.price)) })
    if (s.pressed !== null) marks.push({ kind: 'pressed', at: s.pressed })
    if (s.sold !== null) marks.push({ kind: 'you', at: s.sold })
    if (!over) return { ...shared, round: r, at: s.at, view: 'live', rests: 'live', over, yours: s.sold, marks }
    // The round again, slowly, from the calm before it to fifteen minutes later.
    const at = replayAt(r, captions, still.matches ? Infinity : time() - s.since)
    return { ...shared, round: r, at, view: at < r.price.length - 1 ? 'live' : 'all', rests: 'all', over, yours: s.sold, marks }
  }

  /** Where the detector raised the alarm. An older one stands at the edge of the picture. */
  function alarm(of: Round): Scene['marks'] {
    return of.detector.action === 'held' ? [] : [{ kind: 'detector', at: Math.max(-of.climb.length, of.detector.index) }]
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
    <div className="game" data-phase={phase} onPointerDown={() => setTold(true)}>
      <canvas ref={canvas} aria-hidden="true" />
      <div className="words" ref={words}>
        <header>
          <p>{phase !== 'start' && phase !== 'total' && <>{w.turn(view.turn + 1, PER_GAME)}{PLAYING.has(phase) && <span>, {w.speed}</span>}</>}</p>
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
          {phase === 'start' && <Start {...shared} told={told} onTold={() => setTold(true)} price={() => priceAt(doc.opening, opening())} onAbout={() => setAbout(true)} />}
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
    if (s.phase === 'buying') return rang(rival(r, s.at, doc.delaySteps).does) ? `${w.detector}, ${w.stamp.join(' ')}: ${w.does.out}` : w.buying
    if (s.phase === 'selling') return w.pressed(say(s.pressed!))
    if (s.phase === 'after') return w.second(say(s.pressed!), say(s.sold!))
    if (s.phase === 'result') return verdict(s.outcomes.at(-1)!, language)
    if (s.phase === 'total') return summary(s.outcomes, language)
    if (s.phase !== 'live') return ''
    const sale = detectorSale(r, doc.delaySteps)
    const every = 5000 / doc.stepMs
    const heard = Math.floor(s.at / every) * every
    const { detector, does } = w
    if (heard === 0) return `${say(0)}. ${detector}: ${r.detector.action === 'skipped' ? does.out : does.in}`
    const justSold = sale !== null && s.at >= sale && s.at < sale + every
    return justSold ? `${detector}, ${say(sale)}: ${does.sold}` : say(heard)
  }
}
