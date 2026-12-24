/** Every word on the page, in both languages. */
import type { Verdict } from './game.ts'
import { later, type Round } from './rounds.ts'

export type Language = 'es' | 'en'

const place = { es: 'es-AR', en: 'en-US' } as const
export const money = (value: number, l: Language) => '$' + Math.round(value).toLocaleString(place[l])
export const percent = (share: number) => `${Math.round(share * 100)}%`
export const day = (ms: number, l: Language) =>
  new Date(ms).toLocaleDateString(l === 'es' ? 'es-AR' : 'en-GB', {
    day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC',
  })
/** How many capital letters wide a label is, for the button that fills the screen. */
export const letters = (label: string) => (label.length > 12 ? label.length * 0.84 : label.length)
export const clock = (seconds: number) => `${Math.floor(seconds / 60)}:${String(Math.floor(seconds % 60)).padStart(2, '0')}`

const es = {
  title: '¿Venderías a tiempo?',
  titleLines: ['¿Venderías', 'a tiempo?'],
  lead: 'Una moneda sube de golpe y le ponés $100. Pasó de verdad, a esta velocidad. Puede ser una estafa armada en Telegram o una suba como cualquiera.',
  rival: 'Tenés dos minutos para vender; si no, te queda lo que valga a los quince. Son cinco monedas, contra un detector que estudió cientos de estafas y tampoco ve el futuro.',
  opening: (date: string, top: string, after: number, end: string) =>
    `Lo que se mueve acá pasó el ${date}: $100 eran ${top} a los ${after} segundos y ${end} a los quince minutos.`,
  about: 'De dónde sale esto',
  language: 'Idioma',
  buy: 'Comprar',
  sell: 'Vender',
  buying: 'Comprando…',
  selling: 'Vendiendo…',
  skip: 'Ver cómo terminó',
  next: 'Otra moneda',
  finish: 'Ver el total',
  again: 'Otras cinco',
  restart: 'De nuevo desde la primera',
  turn: (n: number, of: number) => `Moneda ${n} de ${of}`,
  bought: (s: number) => (s < 1 ? 'Compraste $100.' : `Compraste $100 hace ${s} s.`),
  left: (t: string) => `Quedan ${t}.`,
  rising: 'Una moneda empezó a subir.',
  arrives: (s: number) => `Tu compra entra en ${s}.`,
  cost: (seconds: number, was: string) => `Hace ${seconds} segundos costaba ${was}.`,
  beside: {
    stayed: 'El detector la vio venir y no compró.',
    in: 'El detector también compró.',
    sold: (at: string, s: number) => `El detector vendió a ${at}, a los ${s} s.`,
  },
  pressed: (at: string) => `Apretaste a ${at}. Tu orden tarda un segundo.`,
  second: (from: string, to: string) => `Apretaste a ${from} y cobraste ${to}: tu orden tardó un segundo.`,
  kept: 'Te llevaste',
  waited: 'Si hubieras esperado',
  verdict: {
    never: (_gap: string, end: string) => `No vendiste. A los quince minutos te quedaron ${end}.`,
    top: (gap: string, _end: string, possible: string) => `Ganaste ${gap} de los ${possible} que se podían ganar: saliste cerca del pico.`,
    same: () => 'Saliste como entraste.',
    won: (gap: string, _end: string, possible: string) => `Ganaste ${gap} de los ${possible} que se podían ganar.`,
    lost: (gap: string) => `Perdiste ${gap}.`,
  } satisfies Record<Verdict, (gap: string, end: string, possible: string) => string>,
  you: 'Vos',
  detector: 'Detector',
  peak: 'Pico',
  sellers: { pressed: 'apretaste a', never: 'no vendiste' },
  did: {
    skipped: 'no compró',
    held: 'no vendió',
    sold: (s: number) => `vendió a los ${s} s`,
  },
  peakAt: (s: number) => (s < 1 ? 'al comprar' : `a los ${s} s`),
  scam: (coin: string, date: string) => `Era una estafa. El ${date}, un grupo de Telegram mandó a sus miembros a comprar ${coin}.`,
  early: (times: string, cheaper: string | null) =>
    `En la hora anterior alguien ya había comprado ${times} veces lo habitual${cheaper ? `, ${cheaper} más barato que vos` : ''}.`,
  plain: (coin: string, date: string) => `No era una estafa conocida. Nadie registró un anuncio de ${coin} cerca del ${date}.`,
  later: (value: string, sold: boolean) =>
    sold ? `Sin vender, a los quince minutos te quedaban ${value}.` : `A los quince minutos valían ${value}.`,
  odds: (losing: number, usual: boolean) =>
    `${usual ? 'Es lo común' : 'No es lo común'}: en ${losing} de cada 100 estafas, el que no vende pierde plata.`,
  sum: (put: string, got: string) => `Pusiste ${put} y te llevaste ${got}.`,
  beat: 'Le ganaste al detector.',
  beaten: 'Te ganó el detector.',
  even: 'Terminaron iguales.',
  never: 'Sin vender nunca',
  stayed: {
    you: (held: number, of: number) => (held ? `no vendiste ${held} de ${of}` : 'vendiste las cinco'),
    detector: (stayed: number, of: number) => `no compró ${stayed} de ${of}`,
    never: 'a los quince minutos',
  },
  coins: 'Tus cinco monedas',
  column: { coin: 'Moneda', later: '15 min' },
  kinds: { pump: 'Estafa', ordinary: 'Suba común' },
  lessonTitle: 'A qué jugaste',
  lesson: [
    'Se llama pump and dump. Un grupo compra en silencio una moneda chica, anuncia su nombre a miles de seguidores y les vende a ellos mientras corren a comprarla.',
    'El que se entera por el anuncio llega tarde aunque sea rápido: la suba ya empezó y del otro lado de su compra suele estar el que lo organizó.',
  ],
  measured: (losing: number, atOnce: number, pumps: number) =>
    `Medimos ${pumps} estafas reales. En ${losing} de cada 100, el que compró cinco segundos después de que se notara la suba perdió plata a los quince minutos. Comprando en el primer instante en que se nota, en ${atOnce}.`,
  share: 'Compartir mi resultado',
  sent: {
    shared: 'Listo.',
    copied: 'Texto copiado e imagen guardada.',
    saved: 'Imagen guardada. El navegador no dejó copiar el texto.',
    cancelled: '',
    failed: 'No se pudo compartir.',
  },
  card: { put: 'Puse $500 en cinco monedas y me llevé', others: (detector: string, never: string) => `El detector, ${detector}. Sin vender nunca, ${never}.`, sold: 'donde vendí' },
  shareText: (you: string, detector: string) =>
    `Puse $500 en cinco monedas y me llevé ${you}. El detector, ${detector}. ¿Venderías a tiempo?`,
  author: 'Un proyecto de Tomás Vicente, hecho con Claude Code.',
  aboutTitle: 'De dónde sale esto',
  aboutText: (caught: string, wrong: string) => [
    'Cada precio sale de las operaciones reales que publica Binance, de 2018 a 2022, cuarto de segundo por cuarto de segundo. Las estafas son anuncios de grupos de Telegram que juntaron dos equipos de investigación.',
    'Nadie eligió las rondas a mano. Una regla toma las que más se movieron, para arriba o para abajo. Las estafas van de la peor a la mejor para el que no vende. Las subas comunes son las más fuertes al momento de comprar, en días sin anuncio. Que nadie lo haya registrado no prueba que no hubiera un grupo atrás.',
    `A cada ronda la juzga un modelo que aprendió solo con casos anteriores. El umbral de la alarma es uno solo y se fijó con fechas anteriores a octubre de 2020. En las que siguieron, que nunca había visto, avisó en ${caught} de las que subieron 5% o más, y se equivocó ${wrong} veces por cada 100 días de una moneda.`,
    'Comprás cinco segundos después de que empieza la suba, vendés un segundo después de apretar y lo que no vendiste vale lo que valía a los quince minutos. No se descuentan comisiones y tu orden no mueve el precio: en la vida real te iría peor.',
    'No es un consejo financiero.',
  ],
  sources: 'Fuentes',
  events: 'Anuncios: La Sapienza',
  moreEvents: 'Anuncios: Ardia y Bluteau',
  trades: 'Operaciones: Binance',
  code: 'Código',
  close: 'Cerrar',
  loading: 'Trayendo las monedas…',
  failed: 'No pudimos traer las monedas. Revisá la conexión y probá otra vez.',
  retry: 'Probar otra vez',
  chart: { two: '2 min', fifteen: (end: string) => `15 min: ${end}` },
}

const en: typeof es = {
  title: 'Would you sell in time?',
  titleLines: ['Would you', 'sell in time?'],
  lead: 'A coin shoots up and you put in $100. This really happened, at this speed. It may be a scam run from Telegram, or a rise like any other.',
  rival: 'You have two minutes to sell; if you do not, you keep whatever it is worth at fifteen. There are five coins, against a detector that studied hundreds of scams and cannot see the future either.',
  opening: (date, top, after, end) =>
    `What is moving here happened on ${date}: $100 was ${top} after ${after} seconds and ${end} after fifteen minutes.`,
  about: 'Where this comes from',
  language: 'Language',
  buy: 'Buy',
  sell: 'Sell',
  buying: 'Buying…',
  selling: 'Selling…',
  skip: 'See how it ended',
  next: 'Next coin',
  finish: 'See the total',
  again: 'Five more',
  restart: 'Again from the first',
  turn: (n, of) => `Coin ${n} of ${of}`,
  bought: (s) => (s < 1 ? 'You put in $100.' : `You put in $100, ${s} s ago.`),
  left: (t) => `${t} left.`,
  rising: 'A coin has begun to rise.',
  arrives: (s) => `Your order arrives in ${s}.`,
  cost: (seconds, was) => `${seconds} seconds ago it cost ${was}.`,
  beside: {
    stayed: 'The detector saw this coming and stayed out.',
    in: 'The detector bought too.',
    sold: (at, s) => `The detector sold at ${at}, ${s} s in.`,
  },
  pressed: (at) => `You pressed at ${at}. Your order takes one second.`,
  second: (from, to) => `You pressed at ${from} and got ${to}: your order took one second.`,
  kept: 'You took home',
  waited: 'If you had waited',
  verdict: {
    never: (_gap, end) => `You never sold. After fifteen minutes you were left with ${end}.`,
    top: (gap, _end, possible) => `You made ${gap} of the ${possible} there was to make: you got out near the peak.`,
    same: () => 'You left with what you put in.',
    won: (gap, _end, possible) => `You made ${gap} of the ${possible} there was to make.`,
    lost: (gap) => `You lost ${gap}.`,
  },
  you: 'You',
  detector: 'Detector',
  peak: 'Peak',
  sellers: { pressed: 'pressed at', never: 'never sold' },
  did: { skipped: 'stayed out', held: 'never sold', sold: (s) => `sold at ${s} s` },
  peakAt: (s) => (s < 1 ? 'as you bought' : `at ${s} s`),
  scam: (coin, date) => `It was a scam. On ${date}, a Telegram group told its members to buy ${coin}.`,
  early: (times, cheaper) =>
    `In the hour before, somebody had already bought ${times} times the usual amount${cheaper ? `, ${cheaper} cheaper than you` : ''}.`,
  plain: (coin, date) => `It was not a known scam. Nobody recorded an announcement of ${coin} around ${date}.`,
  later: (value, sold) =>
    sold ? `Had you not sold, you would have had ${value} after fifteen minutes.` : `After fifteen minutes it was worth ${value}.`,
  odds: (losing, usual) =>
    `${usual ? 'Most of them end like that' : 'Most of them do not end like that'}: in ${losing} of every 100 scams, whoever never sells loses money.`,
  sum: (put, got) => `You put in ${put} and took home ${got}.`,
  beat: 'You beat the detector.',
  beaten: 'The detector beat you.',
  even: 'You finished even.',
  never: 'Never selling',
  stayed: {
    you: (held, of) => (held ? `never sold ${held} of ${of}` : 'sold all five'),
    detector: (stayed, of) => `stayed out of ${stayed} of ${of}`,
    never: 'after fifteen minutes',
  },
  coins: 'Your five coins',
  column: { coin: 'Coin', later: '15 min' },
  kinds: { pump: 'Scam', ordinary: 'Ordinary rise' },
  lessonTitle: 'What you were playing',
  lesson: [
    'It is called a pump and dump. A group quietly buys a small coin, announces its name to thousands of followers, and sells to them while they rush to buy it.',
    'Whoever learns of it from the announcement is late, however fast they are: the rise has begun, and the other side of their purchase is usually whoever organised it.',
  ],
  measured: (losing, atOnce, pumps) =>
    `We measured ${pumps} real scams. In ${losing} of every 100, whoever bought five seconds after the rise could be seen had lost money fifteen minutes later. Buying in the first instant it can be seen, in ${atOnce}.`,
  share: 'Share my result',
  sent: {
    shared: 'Done.',
    copied: 'Text copied and picture saved.',
    saved: 'Picture saved. The browser did not let us copy the text.',
    cancelled: '',
    failed: 'It could not be shared.',
  },
  card: { put: 'I put $500 into five coins and took home', others: (detector, never) => `The detector, ${detector}. Never selling, ${never}.`, sold: 'where I sold' },
  shareText: (you, detector) =>
    `I put $500 into five coins and took home ${you}. The detector, ${detector}. Would you sell in time?`,
  author: 'A project by Tomás Vicente, made with Claude Code.',
  aboutTitle: 'Where this comes from',
  aboutText: (caught, wrong) => [
    'Every price comes from the real trades that Binance publishes, from 2018 to 2022, a quarter of a second at a time. The scams are announcements by Telegram groups, collected by two research teams.',
    'Nobody picked the rounds by hand. A rule takes the ones that moved most, up or down. The scams go from the worst to the best for somebody who never sells. The ordinary rises are the strongest at the moment of buying, on days without an announcement. That nobody recorded one does not prove there was no group behind them.',
    `Each round is judged by a model that learned only from earlier cases. The threshold of the alarm is a single one, set with dates before October 2020. On the dates that followed, which it had never seen, it raised the alarm in ${caught} of those that rose 5% or more, and was wrong ${wrong} times per 100 days of one coin.`,
    'You buy five seconds after the rise begins, you sell one second after pressing, and whatever you did not sell is worth what it was worth at fifteen minutes. Fees are not taken off and your order does not move the price: in real life you would do worse.',
    'This is not financial advice.',
  ],
  sources: 'Sources',
  events: 'Announcements: La Sapienza',
  moreEvents: 'Announcements: Ardia and Bluteau',
  trades: 'Trades: Binance',
  code: 'Code',
  close: 'Close',
  loading: 'Fetching the coins…',
  failed: 'We could not fetch the coins. Check your connection and try again.',
  retry: 'Try again',
  chart: { two: '2 min', fifteen: (end) => `15 min: ${end}` },
}

export const WORDS = { es, en }
export type Words = typeof es

/** What this coin was, and how it ended. */
export function story(r: Round, losing: number, l: Language, sold: boolean): [string, string] {
  const w = WORDS[l]
  const date = day(r.boughtAt, l)
  const end = w.later(money(later(r) * 100, l), sold)
  if (r.kind === 'ordinary') return [w.plain(r.coin, date), end]
  const times = Math.round(r.before?.timesUsual ?? 0)
  const cheaper = r.before && r.before.price < 0.95 ? percent(1 - r.before.price) : null
  const early = times >= 2 ? ` ${w.early(times.toLocaleString(place[l]), cheaper)}` : ''
  return [w.scam(r.coin, date) + early, `${end} ${w.odds(Math.round(losing * 100), later(r) < 1)}`]
}
