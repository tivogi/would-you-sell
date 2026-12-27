import { useState, type CSSProperties } from 'react'
import { neverSelling, rang, rival, total, type Outcome, type State } from './game.ts'
import { STAKE, detectorSale, later, mostSuspicion, suspicion, type Document, type Round } from './rounds.ts'
import { share, type Sent } from './share.ts'
import { Headline, Money } from './Stretch.tsx'
import { clock, facts, hundred, line, money, summary, times, verdict, type Language, type Words } from './words.ts'
import type { Mark } from './stage.ts'

interface Shared { doc: Document; language: Language; w: Words }
type Playing = Shared & { state: State; round: Round; price: () => number }

/** The three beats are drawn on the chart. The list says them aloud, and to whoever reads with very large letters. What there is to do comes after them. */
export function Start({ w, price, told, onTold, onAbout }: Shared & {
  price: () => number; told: boolean; onTold: () => void; onAbout: () => void
}) {
  return (
    <>
      <h1 aria-label={w.title}>
        <Headline price={price}><span>{w.titleLines[0]}</span><span>{w.titleLines[1]}</span></Headline>
      </h1>
      <ol className="unseen beats">{w.beats.map((b) => <li key={b}>{b}</li>)}</ol>
      <div className={told ? 'lead' : 'unseen'} onFocus={onTold}>
        <p>{w.task}</p>
        <p><Sign mark="detector" /> {w.rival} {w.purpose}</p>
        <p className="past">{w.real} <button className="link" onClick={onAbout}>{w.about}</button></p>
      </div>
    </>
  )
}

/**
 * The other player, always in the same place. Its square fills with what it suspects, and is
 * stamped for good when it raises the alarm. The words under it say the same.
 */
function Rival({ doc, language, w, state, round }: Playing) {
  const { does, has } = rival(round, state.at, doc.delaySteps)
  const { threshold } = doc.facts.detector
  const { detector } = round
  const alarm = rang(does)
  const now = suspicion(round, state.at)
  const most = mostSuspicion(round, state.at)
  const from = line(threshold)
  const why = alarm && detector.action !== 'held' ? w.because(times(detector.timesUsual, language))
    : does === 'kept' ? w.most(hundred(most), from)
    : now === null ? w.waking : w.level(hundred(now), from)
  return (
    <section className="rival" data-does={does} data-rang={alarm || undefined}>
      <h2><Sign mark="detector" /> {w.detector} <b>{money(has * STAKE, language)}</b></h2>
      <div className="eye" style={{ '--level': alarm ? 1 : does === 'kept' ? most : now ?? 0, '--line': threshold } as CSSProperties}>
        {alarm && <b>{w.stamp.map((word) => <span key={word}>{word} </span>)}</b>}
      </div>
      <p>{w.does[does]}</p>
      <p className="why">{why}</p>
    </section>
  )
}

/** The five seconds that anybody needs to react. The price does not wait for them. */
export function Buying(props: Playing) {
  const { doc, language, w, state, price } = props
  const left = Math.max(1, Math.ceil((-state.at * doc.stepMs) / 1000))
  return (
    <div className="duel">
      <h1 className="line">{w.rising} <span>{w.arrives(left)}</span></h1>
      <div className="stake"><Money price={price} language={language} /></div>
      <Rival {...props} />
    </div>
  )
}

export function Live(props: Playing) {
  const { doc, language, w, state, round, price } = props
  const left = Math.ceil(((round.price.length - 1 - state.at) * doc.stepMs) / 1000)
  return (
    <div className="duel">
      <h1 className="line">
        {state.phase === 'selling'
          ? w.pressed(money(round.price[state.pressed!]! * STAKE, language))
          : <>{w.goal} <span>{w.left(clock(left))}</span></>}
      </h1>
      <div className="stake"><Money price={price} language={language} /></div>
      <Rival {...props} />
    </div>
  )
}

export function After(props: Playing) {
  const { language, w, state, round, price } = props
  const pressed = round.price[state.pressed!]! * STAKE
  const got = round.price[state.sold!]!
  return (
    <div className="duel">
      <h1 className="line">{w.second(money(pressed, language), money(got * STAKE, language))}</h1>
      <dl className="pair">
        <div><dt>{w.kept}</dt><dd><Money price={got} language={language} /></dd></div>
        <div className="ghost" aria-hidden="true"><dt>{w.waited}</dt><dd><Money price={price} language={language} /></dd></div>
      </dl>
      <Rival {...props} />
    </div>
  )
}

export function Result({ doc, language, w, outcome }: Shared & { outcome: Outcome }) {
  const { round, you, detector, sold } = outcome
  const top = Math.max(...round.price)
  const at = (step: number) => Math.round((step * doc.stepMs) / 1000)
  const did = round.detector.action === 'sold' ? w.did.sold(at(detectorSale(round, doc.delaySteps)!)) : w.did[round.detector.action]
  return (
    <>
      <h1 className="line">{verdict(outcome, language)}</h1>
      <dl className="three">
        <Amount mark="you" name={w.you} price={you} language={language} note={sold === null ? w.did.never : w.did.you(at(sold))} />
        <Amount mark="detector" name={w.detector} price={detector} language={language} note={did} />
        {sold === null
          ? <Amount mark="peak" name={w.peak} price={top} language={language} note={w.did.top(at(round.price.indexOf(top)))} />
          : <Amount name={w.never} price={later(round)} language={language} note={w.did.waited} />}
      </dl>
      <ul className="story">{facts(round, doc, language).map((f) => <li key={f}>{f}</li>)}</ul>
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
  const say = (v: number) => money(v * STAKE, language)
  const stayed = outcomes.filter((o) => o.round.detector.action === 'skipped').length
  const warned = outcomes.filter((o) => o.round.detector.action !== 'held')
  const worse = warned.filter((o) => later(o.round) < 1).length
  const held = outcomes.filter((o) => o.sold === null).length
  const { losing, pumps } = doc.facts.late
  const { caught, wait } = doc.facts.detector
  const of100 = (share: number) => Math.round(share * 100)
  return (
    <>
      <h1 className="line">{summary(outcomes, language)}</h1>
      <dl className="three">
        <Amount name={w.you} price={you / put} stake={stake} language={language} note={w.stayed.you(held, put)} />
        <Amount name={w.detector} price={detector / put} stake={stake} language={language} note={w.stayed.detector(stayed, put)} />
        <Amount name={w.never} price={never / put} stake={stake} language={language} note={w.stayed.never} />
      </dl>
      <div className="ending">
        <section className="lesson">
          <h2>{w.lessonTitle}</h2>
          {[...w.lesson, w.measured(of100(losing), pumps)].map((p) => <p key={p}>{p}</p>)}
          <h2>{w.purposeTitle}</h2>
          {[w.heeded(warned.length, put, worse), w.why(of100(caught), wait), w.limits].map((p) => <p key={p}>{p}</p>)}
          <button className="link" onClick={onAbout}>{w.about}</button>
        </section>
        <section className="coins">
          <h2>{w.coins}</h2>
          <table>
            <thead><tr><th scope="col">{w.column.coin}</th><th scope="col">{w.you}</th><th scope="col">{w.detector}</th><th scope="col">{w.column.top}</th><th scope="col">{w.column.later}</th></tr></thead>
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
