import { useCallback, useEffect, useState, type CSSProperties } from 'react'
import { Game } from './Game.tsx'
import { loadRounds, type Document } from './rounds.ts'
import { WORDS, letters, type Language } from './words.ts'

const wanted = (): Language => {
  const asked = new URLSearchParams(location.search).get('l')
  if (asked === 'es' || asked === 'en') return asked
  return navigator.language.startsWith('es') ? 'es' : 'en'
}

export function App() {
  const [language, setLanguage] = useState(wanted)
  const [doc, setDoc] = useState<Document | 'loading' | 'failed'>('loading')
  const w = WORDS[language]

  const load = useCallback(() => {
    setDoc('loading')
    loadRounds('rounds.json').then(setDoc, () => setDoc('failed'))
  }, [])
  useEffect(load, [load])
  useEffect(() => {
    document.documentElement.lang = language
    document.title = w.title
    // So that a reload, or a copied address, keeps the language.
    const here = new URL(location.href)
    if (here.searchParams.get('l') === language) return
    here.searchParams.set('l', language)
    history.replaceState(history.state, '', here)
  }, [language, w])

  if (typeof doc !== 'string') return <Game doc={doc} language={language} onLanguage={setLanguage} />
  return (
    <main className="waiting">
      <h1>{w.title}</h1>
      <p role="status">{w[doc]}</p>
      {doc === 'failed' && (
        <button className="act" onClick={load} style={{ '--letters': letters(w.retry) } as CSSProperties}>{w.retry}</button>
      )}
    </main>
  )
}
