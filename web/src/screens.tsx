import { useState } from 'react'
import { best, neverSelling, total, verdict, type Outcome, type State } from './game.ts'
import { STAKE, detectorSale, later, type Document, type Round } from './rounds.ts'
import { share, type Sent } from './share.ts'
import { Headline, Money } from './Stretch.tsx'
import { clock, day, money, story, type Language, type Words } from './words.ts'
import type { Mark } from './stage.ts'

interface Shared { doc: Document; language: Language; w: Words }

export function Start({ doc, language, w, price, onAbout }: Shared & { price: () => number; onAbout: () => void }) {
  const { boughtAt, price: path } = doc.opening
  const top = Math.max(...path)
  const past = w.opening(
    day(boughtAt, language), money(top * STAKE, language),
    Math.round((path.indexOf(top) * doc.stepMs) / 1000), money(later(doc.opening) * STAKE, language),
  )
  return (
    <>
      <h1 aria-label={w.title}>
        <Headline price={price}><span>{w.titleLines[0]}</span><span>{w.titleLines[1]}</span></Headline>
      </h1>
      <div className="lead">
        <p>{w.lead}</p>
        <p>{w.rival}</p>
        <p className="past"><span>{past} </span><button className="link" onClick={onAbout}>{w.about}</button></p>
      </div>
    </>
  )
}

/** The five seconds that anybody needs to react. The price does not wait for them. */
export function Buying({ doc, language, w, state, round, price }: Shared & { state: State; round: Round; price: () => number }) {
  const left = Math.max(1, Math.ceil((-state.at * doc.stepMs) / 1000))
  return (
    <>
      <h1 className="line">{w.rising} <span>{w.arrives(left)}</span></h1>
      <div className="stake"><Money price={price} language={language} /></div>
      <p className="note">{w.cost(Math.round((round.climb.length * doc.stepMs) / 1000), money(round.climb[0]! * STAKE, language))}</p>
    </>
  )
}

export function Live({ doc, language, w, state, round, price }: Shared & { state: State; round: Round; price: () => number }) {
  const seconds = (step: number) => Math.floor((step * doc.stepMs) / 1000)
  const left = Math.ceil(((round.price.length - 1 - state.at) * doc.stepMs) / 1000)
  const sale = detectorSale(round, doc.delaySteps)
  const say = (step: number) => money(round.price[step]! * STAKE, language)
  const beside =
    round.detector.action === 'skipped' ? w.beside.stayed
    : sale !== null && state.at >= sale ? w.beside.sold(say(sale), seconds(sale))
    : w.beside.in
  return (
    <>
      <h1 className="line">{w.bought(seconds(state.at))} <span>{w.left(clock(left))}</span></h1>
      <div className="stake"><Money price={price} language={language} /></div>
      <p className="note">{state.phase === 'selling' ? w.pressed(say(state.pressed!)) : beside}</p>
    </>
  )
}

export function After({ language, w, state, round, price }: Shared & { state: State; round: Round; price: () => number }) {
  const pressed = round.price[state.pressed!]! * STAKE
  const got = round.price[state.sold!]!
  return (
    <>
      <h1 className="line" role="status">{w.second(money(pressed, language), money(got * STAKE, language))}</h1>
      <dl className="pair">
        <div><dt>{w.kept}</dt><dd><Money price={got} language={language} /></dd></div>
        <div className="ghost" aria-hidden="true"><dt>{w.waited}</dt><dd><Money price={price} language={language} /></dd></div>
      </dl>
    </>
  )
}

export function Result({ doc, language, w, outcome }: Shared & { outcome: Outcome }) {
  const { round, you, detector, pressed, sold } = outcome
  const top = Math.max(...round.price)
  const possible = best(round, doc.delaySteps)
  const at = (step: number) => Math.round((step * doc.stepMs) / 1000)
  const sale = detectorSale(round, doc.delaySteps)
  const did = round.detector.action === 'sold' ? w.did.sold(at(sale!)) : w.did[round.detector.action]
  const say = (v: number) => money(v * STAKE, language)
  const gap = say(Math.abs(Math.round(you * STAKE) / STAKE - 1))
  return (
    <>
      <h1 className="line" role="status">{w.verdict[verdict(outcome, possible)](gap, say(you), say(possible - 1))}</h1>
      <dl className="three">
        <Amount mark="you" name={w.you} price={you} language={language}
          note={sold === null ? w.sellers.never : `${w.sellers.pressed} ${say(round.price[pressed!]!)}`} />
        <Amount mark="detector" name={w.detector} price={detector} language={language} note={did} />
        <Amount mark="peak" name={w.peak} price={top} language={language} note={w.peakAt(at(round.price.indexOf(top)))} />
      </dl>
      <div className="story">
        {story(round, doc.facts.late.losing, language, sold !== null).map((p) => <p key={p}>{p}</p>)}
      </div>
    </>
  )
}

function Amount({ mark, name, price, note, language, stake }: {
  mark?: Mark; name: string; price: number; note: string; language: Language; stake?: number
}) {
  return (
    <div>
      <dt>{mark && <Sign mark={mark} />} {name}</dt>
      <dd><Money price={price} language={language} stake={stake} /></dd>
      <dd className="did">{note}</dd>
    </div>
  )
}

/** The shape that marks the same moment on the chart. */
const Sign = ({ mark }: { mark: Mark }) => (
  <svg className="sign" viewBox="-12 -12 24 24" aria-hidden="true">
    {mark === 'detector' ? <rect x="-8.5" y="-8.5" width="17" height="17" />
      : mark === 'peak' ? <path d="M0 11.5 11-7.5H-11Z" />
      : <circle r="10" />}
  </svg>
)

export function Total({ doc, language, w, outcomes, onAbout }: Shared & { outcomes: Outcome[]; onAbout: () => void }) {
  const [sent, setSent] = useState<Sent | null>(null)
  const you = total(outcomes, 'you')
  const detector = total(outcomes, 'detector')
  const never = neverSelling(outcomes)
  const put = outcomes.length
  const stake = put * STAKE
  const close = Math.round(you * STAKE) === Math.round(detector * STAKE)
  const say = (v: number) => money(v * STAKE, language)
  const stayed = outcomes.filter((o) => o.round.detector.action === 'skipped').length
  const held = outcomes.filter((o) => o.sold === null).length
  const { losing, losingAtOnce, pumps } = doc.facts.late
  const hundred = (share: number) => Math.round(share * 100)
  return (
    <>
      <h1 className="line" role="status">{w.sum(say(put), say(you))} {close ? w.even : you > detector ? w.beat : w.beaten}</h1>
      <dl className="three">
        <Amount name={w.you} price={you / put} stake={stake} language={language} note={w.stayed.you(held, put)} />
        <Amount name={w.detector} price={detector / put} stake={stake} language={language} note={w.stayed.detector(stayed, put)} />
        <Amount name={w.never} price={never / put} stake={stake} language={language} note={w.stayed.never} />
      </dl>
      <div className="ending">
        <section className="lesson">
          <h2>{w.lessonTitle}</h2>
          <p>{w.measured(hundred(losing), hundred(losingAtOnce), pumps)}</p>
          {w.lesson.map((p) => <p key={p}>{p}</p>)}
          <button className="link" onClick={onAbout}>{w.about}</button>
        </section>
        <section className="coins">
          <h2>{w.coins}</h2>
          <table>
            <thead><tr><th scope="col">{w.column.coin}</th><th scope="col">{w.you}</th><th scope="col">{w.detector}</th><th scope="col">{w.peak}</th><th scope="col">{w.column.later}</th></tr></thead>
            <tbody>
              {outcomes.map((o) => (
                <tr key={o.round.id}>
                  <th scope="row">{o.round.coin} <span>{w.kinds[o.round.kind]}</span></th>
                  <td>{say(o.you)}</td>
                  <td>{say(o.detector)}</td>
                  <td>{say(Math.max(...o.round.price))}</td>
                  <td>{say(later(o.round))}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p>
            <button className="second" onClick={() => {
              setSent(null)
              share({ outcomes, you, detector, never, language }).then(setSent)
            }}>{w.share}</button>
            <span role="status">{sent && w.sent[sent]}</span>
          </p>
        </section>
      </div>
      <p className="author">{w.author}</p>
    </>
  )
}
