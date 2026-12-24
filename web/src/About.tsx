import { useEffect, useRef } from 'react'
import type { Document } from './rounds.ts'
import { WORDS, percent, type Language, type Words } from './words.ts'

/** Known only when it is published: VITE_REPO=https://… npm run build */
const repo: string | undefined = import.meta.env.VITE_REPO

export function About({ doc, language, w, onClose }: { doc: Document; language: Language; w: Words; onClose: () => void }) {
  const dialog = useRef<HTMLDialogElement>(null)
  useEffect(() => {
    dialog.current!.showModal()
    dialog.current!.querySelector('h2')!.focus() // and not the first link, far below
  }, [])
  const { caught, falsePer100Days } = doc.facts.detector
  const wrong = falsePer100Days.toLocaleString(language === 'es' ? 'es-AR' : 'en-US', { maximumFractionDigits: 1 })
  const links = [
    ['https://github.com/SystemsLab-Sapienza/pump-and-dump-dataset', w.events],
    ['https://doi.org/10.1016/j.irfa.2024.103479', w.moreEvents],
    ['https://data.binance.vision', w.trades],
    ...(repo ? [[repo, w.code]] : []),
  ] as [string, string][]
  return (
    <dialog ref={dialog} onClose={onClose} onClick={(e) => e.target === dialog.current && dialog.current!.close()} aria-labelledby="about">
      <div>
        <div className="top">
          <h2 id="about" tabIndex={-1}>{WORDS[language].aboutTitle}</h2>
          <button className="second" onClick={() => dialog.current!.close()}>{w.close}</button>
        </div>
        {w.aboutText(percent(caught), wrong).map((p) => <p key={p}>{p}</p>)}
        <h3>{w.sources}</h3>
        <ul>{links.map(([url, name]) => <li key={url}><a href={url} target="_blank" rel="noreferrer">{name}</a></li>)}</ul>
        <p>{w.author}</p>
      </div>
    </dialog>
  )
}
