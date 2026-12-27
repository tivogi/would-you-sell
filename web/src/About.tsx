import { useEffect, useRef } from 'react'
import { STAKE, later, type Document } from './rounds.ts'
import { WORDS, day, line, money, percent, type Language, type Words } from './words.ts'

/** Known only when it is published: VITE_REPO=https://… npm run build */
const repo: string | undefined = import.meta.env.VITE_REPO

export function About({ doc, language, w, onClose }: { doc: Document; language: Language; w: Words; onClose: () => void }) {
  const dialog = useRef<HTMLDialogElement>(null)
  useEffect(() => {
    dialog.current!.showModal()
    dialog.current!.querySelector('h2')!.focus() // and not the first link, far below
  }, [])
  const { caught, falsePer100Days, wait, threshold } = doc.facts.detector
  const wrong = falsePer100Days.toLocaleString(language === 'es' ? 'es-AR' : 'en-US', { maximumFractionDigits: 1 })
  const { boughtAt, price } = doc.opening
  const top = Math.max(...price)
  const opening = w.opening(
    day(boughtAt, language), money(top * STAKE, language),
    Math.round((price.indexOf(top) * doc.stepMs) / 1000), money(later(doc.opening) * STAKE, language),
  )
  const { detector, cases, rules } = w.aboutText
  const parts: [string, string[]][] = [
    [detector.title, detector.text(percent(caught), wait, wrong, line(threshold))],
    [cases.title, cases.text(opening)],
    [rules.title, rules.text],
  ]
  const links = [
    ['https://github.com/SystemsLab-Sapienza/pump-and-dump-dataset', w.events],
    ['https://doi.org/10.1016/j.irfa.2024.103479', w.moreEvents],
    ['https://data.binance.vision', w.trades],
    ...(repo ? [[repo, w.code]] : []),
  ] as [string, string][]
  return (
    // oxlint-disable-next-line click-events-have-key-events, no-noninteractive-element-interactions -- Escape already closes a dialog; this is the click outside
    <dialog ref={dialog} onClose={onClose} onClick={(e) => e.target === dialog.current && dialog.current!.close()} aria-labelledby="about">
      <div>
        <div className="top">
          <h2 id="about" tabIndex={-1}>{WORDS[language].aboutTitle}</h2>
          <button className="second" onClick={() => dialog.current!.close()}>{w.close}</button>
        </div>
        {parts.map(([title, text]) => (
          <section key={title}>
            <h3>{title}</h3>
            {text.map((p) => <p key={p}>{p}</p>)}
          </section>
        ))}
        <h3>{w.sources}</h3>
        <ul>{links.map(([url, name]) => <li key={url}><a href={url} target="_blank" rel="noreferrer">{name}</a></li>)}</ul>
        <p>{w.author}</p>
      </div>
    </dialog>
  )
}
