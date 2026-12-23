import { useState } from 'react'
import { total, verdict, type Outcome, type State } from './game.ts'
import { STAKE, detectorSale, type Document, type Round } from './rounds.ts'
import { share } from './share.ts'
import { Headline, Money } from './Stretch.tsx'
import { clock, day, money, story, type Language, type Words } from './words.ts'
import type { Mark } from './stage.ts'

interface Shared { doc: Document; language: Language; w: Words }

export function Start({ doc, language, w, price, onAbout }: Shared & { price: () => number; onAbout: () => void }) {
  const [first, second] = split(w.title)
  const { boughtAt, price: path, later } = doc.opening
  const top = Math.max(...path)
  const past = w.opening(
    day(boughtAt, language), money(top * STAKE, language),
    Math.round((path.indexOf(top) * doc.stepMs) / 1000), money(later * STAKE, language),
  )
  return (
    <>
      <h1 aria-label={w.title}>
        <Headline price={price}><span>{first}</span><span>{second}</span></Headline>
      </h1>
      <div className="lead">
        <p>{w.lead}</p>
        <p>{w.rival}</p>
        <p className="past">{past} <button className="link" onClick={onAbout}>{w.about}</button></p>
      </div>
    </>
  )
}

/** Two lines of about the same length. */
function split(title: string): [string, string] {
  const words = title.split(' ')
  const middle = Math.ceil((words.length - 1) / 2)
  return [words.slice(0, middle).join(' '), words.slice(middle).join(' ')]
}

export function Live({ doc, language, w, state, round, price }: Shared & { state: State; round: Round; price: () => number }) {
  const seconds = Math.floor((state.at * doc.stepMs) / 1000)
  const left = Math.ceil(((round.price.length - 1 - state.at) * doc.stepMs) / 1000)
  const seen = round.price.slice(0, Math.floor(state.at) + 1)
  const still = seconds < 20 && Math.max(...seen) < 1.01 && Math.min(...seen) > 0.99
  const sale = detectorSale(round, doc.delaySteps)
  const note =
    state.phase === 'selling' ? w.pressed(money(round.price[state.pressed!]! * STAKE, language))
    : sale !== null && state.at >= sale ? w.rang(money(round.price[sale]! * STAKE, language))
    : still ? w.waiting
    : ''
  return (
    <>
      <h1 className="line">{w.bought(seconds)} <span>{w.left(clock(left))}</span></h1>
      <div className="stake"><Money price={price} language={language} /></div>
      <p className="note">{note}</p>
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
  const at = (step: number) => Math.round((step * doc.stepMs) / 1000)
  const sale = detectorSale(round, doc.delaySteps)
  const did = round.detector.action === 'sold' ? w.did.sold(at(sale!)) : w.did[round.detector.action]
  const gap = money(Math.abs(you - 1) * STAKE, language)
  return (
    <>
      <h1 className="line" role="status">{w.verdict[verdict(outcome)](gap)}</h1>
      <dl className="three">
        <Amount mark="you" name={w.you} price={you} language={language}
          note={sold === null ? w.sellers.never : `${w.sellers.pressed} ${money(round.price[pressed!]! * STAKE, language)}`} />
        <Amount mark="detector" name={w.detector} price={detector} language={language} note={did} />
        <Amount mark="peak" name={w.peak} price={top} language={language} note={w.peakAt(at(round.price.indexOf(top)))} />
      </dl>
      <div className="story">
        {story(round, doc.facts.late.losing, language).map((p) => <p key={p}>{p}</p>)}
      </div>
    </>
  )
}

function Amount({ mark, name, price, note, language }: { mark: Mark; name: string; price: number; note: string; language: Language }) {
  return (
    <div>
      <dt><Sign mark={mark} /> {name}</dt>
      <dd><Money price={price} language={language} /></dd>
      <dd className="did">{note}</dd>
    </div>
  )
}

/** The shape that marks the same moment on the chart. */
const Sign = ({ mark }: { mark: Mark }) => (
  <svg className="sign" viewBox="-12 -12 24 24" aria-hidden="true">
    {mark === 'detector' ? <rect x="-8.5" y="-8.5" width="17" height="17" />
      : mark === 'peak' ? <path d="M0-11.5 11 7.5H-11Z" />
      : <circle r="10" />}
  </svg>
)

export function Total({ doc, language, w, outcomes, onAbout }: Shared & { outcomes: Outcome[]; onAbout: () => void }) {
  const [sent, setSent] = useState(false)
  const you = total(outcomes, 'you')
  const detector = total(outcomes, 'detector')
  const put = outcomes.length
  const close = Math.round(you * STAKE) === Math.round(detector * STAKE)
  const say = (v: number) => money(v * STAKE, language)
  return (
    <>
      <h1 className="line" role="status">{w.sum(say(put))} {close ? w.even : you > detector ? w.beat : w.beaten}</h1>
      <dl className="pair">
        <div><dt>{w.you}</dt><dd><Money price={you / put} stake={put * STAKE} language={language} /></dd></div>
        <div><dt>{w.detector}</dt><dd><Money price={detector / put} stake={put * STAKE} language={language} /></dd></div>
      </dl>
      <div className="wide">
        <table>
          <thead><tr><th scope="col">{w.column.coin}</th><th scope="col">{w.column.kind}</th><th scope="col">{w.you}</th><th scope="col">{w.detector}</th><th scope="col">{w.peak}</th></tr></thead>
          <tbody>
            {outcomes.map((o) => (
              <tr key={o.round.id}>
                <th scope="row">{o.round.coin}</th>
                <td>{w.kinds[o.round.kind]}</td>
                <td>{say(o.you)}</td>
                <td>{say(o.detector)}</td>
                <td>{say(Math.max(...o.round.price))}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <p>
          <button className="second" onClick={() => share({ you, detector, put, language }).then(setSent)}>{w.share}</button>
          <span role="status">{sent ? w.shared : ''}</span>
        </p>
      </div>
      <section className="lesson">
        <h2>{w.lessonTitle}</h2>
        {w.lesson.map((p) => <p key={p}>{p}</p>)}
        <p>{w.measured(Math.round(doc.facts.late.losing * 100), doc.facts.late.pumps)}</p>
        <button className="link" onClick={onAbout}>{w.about}</button>
      </section>
    </>
  )
}
