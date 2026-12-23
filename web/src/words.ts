/** Every word on the page, in both languages. */
import type { Verdict } from './game.ts'
import type { Round } from './rounds.ts'

export type Language = 'es' | 'en'

const place = { es: 'es-AR', en: 'en-US' } as const
export const money = (value: number, l: Language) => '$' + Math.round(value).toLocaleString(place[l])
export const percent = (share: number) => `${Math.round(share * 100)}%`
export const day = (ms: number, l: Language) =>
  new Date(ms).toLocaleDateString(l === 'es' ? 'es-AR' : 'en-GB', {
    day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC',
  })
export const clock = (seconds: number) => `${Math.floor(seconds / 60)}:${String(Math.floor(seconds % 60)).padStart(2, '0')}`

const es = {
  title: '¿Vendías a tiempo?',
  lead: 'Una moneda sube de golpe y le ponés $100. Pasó de verdad, a esta velocidad. Puede ser una estafa armada en Telegram o una suba como cualquiera.',
  rival: 'Son cinco monedas. Jugás contra un detector que estudió cientos de estafas. Él tampoco ve el futuro.',
  opening: (date: string, top: string, after: number, end: string) =>
    `Lo que se mueve acá pasó el ${date}: $100 eran ${top} a los ${after} segundos y ${end} a los quince minutos.`,
  about: 'De dónde sale esto',
  language: 'Idioma',
  buy: 'Comprar',
  sell: 'Vender',
  selling: 'Vendiendo…',
  skip: 'Ver cómo terminó',
  next: 'Otra moneda',
  finish: 'Ver el total',
  again: 'Otras cinco',
  turn: (n: number, of: number) => `Moneda ${n} de ${of}`,
  bought: (s: number) => (s < 1 ? 'Compraste $100.' : `Compraste $100 hace ${s} s.`),
  left: (t: string) => `Quedan ${t}.`,
  waiting: 'Todavía no se movió. Están entrando los primeros.',
  rang: (at: string) => `El detector acaba de vender a ${at}.`,
  pressed: (at: string) => `Apretaste a ${at}. Tu orden tarda un segundo.`,
  second: (from: string, to: string) => `Apretaste a ${from} y cobraste ${to}: tu orden tardó un segundo.`,
  kept: 'Te llevaste',
  waited: 'Si hubieras esperado',
  verdict: {
    never: () => 'No vendiste.',
    top: () => 'Saliste casi en lo más alto.',
    same: () => 'Saliste como entraste.',
    won: (gap: string) => `Ganaste ${gap}.`,
    lost: (gap: string) => `Perdiste ${gap}.`,
  } satisfies Record<Verdict, (gap: string) => string>,
  you: 'Vos',
  detector: 'Detector',
  peak: 'Pico',
  sellers: { pressed: 'apretaste a', never: 'no vendiste' },
  did: {
    skipped: 'no llegó a comprar',
    held: 'no vendió',
    sold: (s: number) => `vendió a los ${s} s`,
  },
  peakAt: (s: number) => `a los ${s} s`,
  scam: (coin: string, date: string) => `Era una estafa. El ${date}, un grupo de Telegram les dijo a sus miembros que compraran ${coin}.`,
  early: (times: string, cheaper: string | null) =>
    `En la hora anterior alguien ya había comprado ${times} veces lo habitual${cheaper ? `, y pagó ${cheaper} menos que vos` : ''}.`,
  plain: (coin: string, date: string) => `No era una estafa conocida. Nadie registró un anuncio de ${coin} cerca del ${date}.`,
  later: (value: string) => `A los quince minutos, tus $100 valían ${value}.`,
  odds: (losing: number, usual: boolean) =>
    `${usual ? 'Es lo común' : 'No es lo común'}: de cada 100 que compran así de tarde, ${losing} pierden plata.`,
  sum: (put: string) => `Pusiste ${put} en cinco monedas.`,
  beat: 'Le ganaste al detector.',
  beaten: 'Te ganó el detector.',
  even: 'Terminaron iguales.',
  column: { coin: 'Moneda', kind: 'Qué era' },
  kinds: { pump: 'Estafa', ordinary: 'Suba común' },
  lessonTitle: 'Qué acabás de jugar',
  lesson: [
    'Se llama pump and dump. Un grupo compra en silencio una moneda chica, anuncia su nombre a miles de seguidores y les vende a ellos mientras corren a comprarla.',
    'El que se entera por el anuncio llega tarde aunque sea rápido: la suba ya empezó y del otro lado de su compra suele estar el que lo organizó.',
  ],
  measured: (losing: number, pumps: number) =>
    `Lo medimos en ${pumps} estafas. De cada 100 personas que compran cinco segundos después de que empieza la suba, ${losing} pierden plata a los quince minutos.`,
  share: 'Compartir mi resultado',
  shared: 'Texto copiado e imagen guardada.',
  shareText: (you: string, detector: string) =>
    `Puse $500 en cinco monedas y me llevé ${you}. El detector, ${detector}. ¿Vendías a tiempo?`,
  aboutTitle: 'De dónde sale esto',
  aboutText: (caught: string, wrong: string) => [
    'Cada precio sale de las operaciones reales que publica Binance, de 2018 a 2022, cuarto de segundo por cuarto de segundo. Las estafas son anuncios de grupos de Telegram que juntaron dos equipos de investigación.',
    'Nadie eligió las rondas a mano. Una regla toma las estafas que más se movieron, repartidas de la peor a la mejor para el que compra tarde. Las subas comunes son las más fuertes de días sin anuncio. Que nadie lo haya registrado no prueba que no hubiera un grupo atrás.',
    `El detector aprendió solo con estafas anteriores a cada ronda. En fechas que nunca había visto, con este mismo umbral, avisó en ${caught} de las que subieron 5% o más, y se equivocó ${wrong} veces por cada 100 días de una moneda.`,
    'Comprás cinco segundos después de que empieza la suba. No se descuentan comisiones y tu orden no mueve el precio: en la vida real te iría peor.',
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
  chart: 'El precio durante los dos minutos.',
}

const en: typeof es = {
  title: 'Would you sell in time?',
  lead: 'A coin shoots up and you put in $100. This really happened, at this speed. It may be a scam run from Telegram, or a rise like any other.',
  rival: 'There are five coins. You play against a detector that studied hundreds of scams. It cannot see the future either.',
  opening: (date, top, after, end) =>
    `What is moving here happened on ${date}: $100 was ${top} after ${after} seconds and ${end} after fifteen minutes.`,
  about: 'Where this comes from',
  language: 'Language',
  buy: 'Buy',
  sell: 'Sell',
  selling: 'Selling…',
  skip: 'See how it ended',
  next: 'Next coin',
  finish: 'See the total',
  again: 'Five more',
  turn: (n, of) => `Coin ${n} of ${of}`,
  bought: (s) => (s < 1 ? 'You bought $100 worth.' : `You bought $100 worth ${s} s ago.`),
  left: (t) => `${t} left.`,
  waiting: 'It has not moved yet. The first buyers are coming in.',
  rang: (at) => `The detector has just sold at ${at}.`,
  pressed: (at) => `You pressed at ${at}. Your order takes one second.`,
  second: (from, to) => `You pressed at ${from} and got ${to}: your order took one second.`,
  kept: 'You took home',
  waited: 'If you had waited',
  verdict: {
    never: () => 'You never sold.',
    top: () => 'You got out near the very top.',
    same: () => 'You left with what you put in.',
    won: (gap) => `You made ${gap}.`,
    lost: (gap) => `You lost ${gap}.`,
  },
  you: 'You',
  detector: 'Detector',
  peak: 'Peak',
  sellers: { pressed: 'pressed at', never: 'never sold' },
  did: { skipped: 'never bought', held: 'never sold', sold: (s) => `sold at ${s} s` },
  peakAt: (s) => `at ${s} s`,
  scam: (coin, date) => `It was a scam. On ${date}, a Telegram group told its members to buy ${coin}.`,
  early: (times, cheaper) =>
    `In the hour before, somebody had already bought ${times} times the usual amount${cheaper ? ` and paid ${cheaper} less than you` : ''}.`,
  plain: (coin, date) => `It was not a known scam. Nobody recorded an announcement of ${coin} around ${date}.`,
  later: (value) => `After fifteen minutes, your $100 was worth ${value}.`,
  odds: (losing, usual) =>
    `${usual ? 'That is the usual end' : 'That is not the usual end'}: of every 100 people who buy this late, ${losing} lose money.`,
  sum: (put) => `You put ${put} into five coins.`,
  beat: 'You beat the detector.',
  beaten: 'The detector beat you.',
  even: 'You finished even.',
  column: { coin: 'Coin', kind: 'What it was' },
  kinds: { pump: 'Scam', ordinary: 'Ordinary rise' },
  lessonTitle: 'What you have just played',
  lesson: [
    'It is called a pump and dump. A group quietly buys a small coin, announces its name to thousands of followers, and sells to them while they rush to buy it.',
    'Whoever learns of it from the announcement is late, however fast they are: the rise has begun, and the other side of their purchase is usually whoever organised it.',
  ],
  measured: (losing, pumps) =>
    `We measured it on ${pumps} scams. Of every 100 people who buy five seconds after the rise begins, ${losing} have lost money fifteen minutes later.`,
  share: 'Share my result',
  shared: 'Text copied and picture saved.',
  shareText: (you, detector) =>
    `I put $500 into five coins and took home ${you}. The detector, ${detector}. Would you sell in time?`,
  aboutTitle: 'Where this comes from',
  aboutText: (caught, wrong) => [
    'Every price comes from the real trades that Binance publishes, from 2018 to 2022, a quarter of a second at a time. The scams are announcements by Telegram groups, collected by two research teams.',
    'Nobody picked the rounds by hand. A rule takes the scams that moved most, spread from the worst to the best for a late buyer. The ordinary rises are the strongest from days without an announcement. That nobody recorded one does not prove there was no group behind them.',
    `The detector learned only from scams older than each round. On dates it had never seen, with this same threshold, it raised the alarm in ${caught} of those that rose 5% or more, and was wrong ${wrong} times per 100 days of one coin.`,
    'You buy five seconds after the rise begins. Fees are not taken off and your order does not move the price: in real life you would do worse.',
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
  chart: 'The price during the two minutes.',
}

export const WORDS = { es, en }
export type Words = typeof es

/** What this coin was, and how it ended. */
export function story(r: Round, losing: number, l: Language): [string, string] {
  const w = WORDS[l]
  const date = day(r.boughtAt, l)
  const later = w.later(money(r.later * 100, l))
  if (r.kind === 'ordinary') return [w.plain(r.coin, date), later]
  const times = Math.round(r.before?.timesUsual ?? 0)
  const cheaper = r.before && r.before.price < 0.95 ? percent(1 - r.before.price) : null
  const early = times >= 2 ? ` ${w.early(times.toLocaleString(place[l]), cheaper)}` : ''
  return [w.scam(r.coin, date) + early, `${later} ${w.odds(Math.round(losing * 100), r.later < 1)}`]
}
