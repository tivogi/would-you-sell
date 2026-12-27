/** Every word on the page, in both languages. */
import { total, winner, type Doing, type Outcome } from './game.ts'
import { SECOND, STAKE, mostSuspicion, type Document, type Round } from './rounds.ts'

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
  beats: [
    'Un grupo arregla por Telegram comprar la misma moneda a la vez.',
    'Compran todos juntos y el precio salta.',
    'Los que lo organizaron les venden a los que llegan tarde. Y cae.',
  ],
  spotted: (s: number) => `El detector la marca acá, a los ${s} segundos.`,
  task: 'Te toca llegar tarde con $100. Vendé antes de que caiga.',
  rival: 'Jugás contra un detector: un modelo que aprendió de estafas reales.',
  purpose: 'Si una suba parece armada, avisa para que no entres.',
  real: 'Son cinco monedas reales, a la velocidad que tuvieron. No todas son estafas.',
  about: 'Cómo funciona',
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
  turn: (n: number, of: number) => `Caso real ${n} de ${of}`,
  speed: 'a la velocidad que tuvo',
  rising: 'Esta moneda empezó a subir.',
  arrives: (s: number) => `Tu compra entra en ${s}.`,
  goal: 'Vendé antes de que caiga.',
  left: (t: string) => `Quedan ${t}.`,
  does: {
    watching: 'Está mirando la suba.',
    out: 'Avisó y no compra.',
    in: 'Compró con vos. Todavía no avisó.',
    kept: 'La miró un minuto y no avisó. No la vende.',
    selling: 'Avisó y está vendiendo.',
    sold: 'Avisó y vendió.',
  } satisfies Record<Doing, string>,
  waking: 'La suba recién empieza.',
  stamp: ['Parece', 'armada'],
  level: (score: number, from: number) => `Sospecha ${score} de 100. Avisa desde ${from}.`,
  most: (score: number, from: number) => `Llegó a sospechar ${score} de 100. Avisa desde ${from}.`,
  because: (times: string) => `Se operó ${times} veces lo habitual.`,
  alarm: { long: 'El detector avisa desde esta línea', short: 'Alarma' },
  pressed: (at: string) => `Apretaste a ${at}. La orden tarda un segundo.`,
  second: (from: string, to: string) => `Apretaste a ${from} y cobraste ${to}: la orden tardó un segundo.`,
  kept: 'Te llevaste',
  waited: 'Si hubieras esperado',
  marks: {
    long: {
      start: (was: string) => `Acá empezó la suba: valía ${was}`,
      before: (_: string) => 'El detector ya había avisado',
      warned: (s: string) => `Acá avisó el detector, ${s} s después`,
      bought: (s: string) => `Acá compraste, ${s} s tarde`,
      detectorSold: (at: string) => `Acá avisó el detector y vendió: ${at}`,
      sold: (at: string) => `Acá vendiste: ${at}`,
      top: (at: string) => `Lo más alto: ${at}`,
      end: (at: string) => `A los 15 minutos: ${at}`,
    },
    short: {
      start: (was: string) => `Empezó: ${was}`,
      before: (_: string) => 'El detector ya avisó',
      warned: (_: string) => 'Avisó el detector',
      bought: (_: string) => 'Compraste: $100',
      detectorSold: (at: string) => `El detector vendió: ${at}`,
      sold: (at: string) => `Vendiste: ${at}`,
      top: (at: string) => `Máximo: ${at}`,
      end: (at: string) => `15 min: ${at}`,
    },
  },
  paid: 'Pusiste $100',
  two: '2 min',
  was: {
    scam: 'Era una estafa.',
    missed: 'Era una estafa y el detector no la vio.',
    alone: 'Esta subió sola.',
    wrong: 'Esta subió sola: fue una falsa alarma.',
  },
  winner: {
    you: {
      skipped: 'Le ganaste al detector, que no quiso entrar.',
      held: 'Le ganaste al detector, que nunca vendió.',
      sold: 'Le ganaste al detector, que avisó y vendió.',
    },
    detector: {
      skipped: 'Te ganó el detector: avisó y no entró.',
      held: 'Te ganó el detector, que no avisó ni vendió.',
      sold: 'Te ganó el detector: avisó y vendió.',
    },
    even: {
      skipped: 'Empataste con el detector, que no entró.',
      held: 'Empataste con el detector, que no avisó.',
      sold: 'Empataste con el detector, que avisó y vendió.',
    },
  },
  you: 'Vos',
  detector: 'Detector',
  never: 'Sin vender',
  peak: 'Máximo',
  did: {
    you: (s: number) => `vendiste a los ${s}\u00a0s`,
    never: 'no vendiste',
    skipped: 'avisó y no compró',
    held: 'no avisó ni vendió',
    sold: (s: number) => `avisó y vendió a los ${s}\u00a0s`,
    waited: 'a los 15 minutos',
    top: (s: number) => (s < 1 ? 'al comprar' : `a los ${s}\u00a0s`),
  },
  facts: {
    scam: (coin: string, date: string) => `${coin}, ${date}: un grupo de Telegram mandó a comprarla.`,
    cheaper: (share: string) => `En la hora anterior alguien ya compraba, ${share} más barato que vos.`,
    more: (times: string) => `En la hora anterior alguien ya compraba ${times} veces lo habitual.`,
    alone: (coin: string, date: string) => `${coin}, ${date}: nadie registró un anuncio.`,
    caught: (when: string, times: string) => `El detector avisó ${when}: en cinco segundos se operó ${times} veces lo habitual.`,
    wrong: (when: string, times: string) => `El detector se equivocó: avisó ${when}, porque se operó ${times} veces lo habitual.`,
    quiet: (score: number, from: number) => `Al detector no le pareció armada: llegó a sospechar ${score} de 100 y avisa desde ${from}.`,
    missed: (score: number, from: number) => `Al detector se le escapó: llegó a sospechar ${score} de 100 y avisa desde ${from}.`,
    after: (s: number) => (s === 1 ? 'al primer segundo' : `a los ${s} s`),
    ahead: 'antes de esta suba',
  },
  sum: (put: string, got: string) => `Pusiste ${put} y te llevaste ${got}.`,
  beat: 'Le ganaste al detector.',
  beaten: 'Te ganó el detector.',
  even: 'Terminaron iguales.',
  stayed: {
    you: (held: number, of: number) => (held ? `no vendiste ${held} de ${of}` : 'vendiste las cinco'),
    detector: (stayed: number, of: number) => `no compró ${stayed} de ${of}`,
    never: 'a los 15 minutos',
  },
  coins: 'Tus cinco monedas',
  column: { coin: 'Moneda', later: '15 min', top: 'Máximo' },
  kinds: { pump: 'Estafa', ordinary: 'Subió sola' },
  lessonTitle: 'Qué acabás de ver',
  lesson: [
    'Se llama pump and dump. Un grupo arregla por Telegram comprar la misma moneda a la vez. El precio salta, y los que lo organizaron les venden a los que llegan tarde.',
  ],
  measured: (losing: number, pumps: number) =>
    `Medimos ${pumps} estafas reales. En ${losing} de cada 100, el que compró cinco segundos tarde y esperó quince minutos perdió plata.`,
  purposeTitle: 'Para qué sirve el detector',
  heeded: (warned: number, of: number, losing: number) =>
    `Para no entrar. En estas ${of} avisó en ${warned}${losing ? `, y en ${losing} de esas quien esperó quince minutos perdió plata` : ''}.`,
  why: (caught: number, wait: number) =>
    `Para una persona, cinco segundos ya es tarde. De las estafas que nunca había visto y subieron 5% o más, avisó en ${caught} de cada 100, la mitad en ${wait} s o menos.`,
  limits: 'No sabe cuándo conviene vender ni promete ganancias. Reconoce cómo empieza una estafa, y a veces avisa de más.',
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
  aboutTitle: 'Cómo funciona',
  aboutText: {
    detector: {
      title: 'Qué hace el detector',
      text: (caught: string, wait: number, wrong: string, from: number) => [
        'Cuando una moneda sube de golpe, la mira segundo a segundo durante un minuto: cuánto sube, cuánto se compra y cuántas operaciones hay, comparado con el día anterior. No sabe el nombre, la fecha ni lo que viene.',
        'Es un modelo de machine learning. Aprendió de casos anteriores, estafas y subas comunes, y contesta una sola pregunta: ¿esta suba parece armada? No predice el pico ni cuándo conviene vender.',
        `El cuadrado se llena con su sospecha, de 0 a 100, y las barras bajo el precio la muestran segundo a segundo. Es un puntaje, no una probabilidad. Desde ${from} avisa, y el cuadrado queda sellado: parece armada.`,
        'Su plata sale de ahí. Si avisa antes de que entre tu compra, no compra y se queda con $100. Si avisa después, vende, y su orden tarda un segundo como la tuya. Si no avisa, se queda con la moneda y cobra lo que vale a los quince minutos.',
        `En fechas que nunca había visto avisó en ${caught} de las estafas que subieron 5% o más, la mitad en ${wait} s o menos, y se equivocó ${wrong} veces por cada 100 días de una moneda. El umbral de la alarma es uno solo y se fijó con fechas anteriores a octubre de 2020.`,
      ],
    },
    cases: {
      title: 'De dónde salen los casos',
      text: (opening: string) => [
        'Cada precio sale de las operaciones reales que publica Binance, de 2018 a 2022, cuarto de segundo por cuarto de segundo. Las estafas son anuncios de grupos de Telegram que juntaron dos equipos de investigación.',
        'Nadie eligió las rondas a mano. Una regla toma las que más se movieron, para arriba o para abajo. Las estafas van de la peor a la mejor para el que no vende. Las otras son las subas más fuertes al momento de comprar, en días sin anuncio. Que nadie lo haya registrado no prueba que no hubiera un grupo atrás.',
        opening,
      ],
    },
    rules: {
      title: 'Las reglas',
      text: [
        'Comprás cinco segundos después de que empieza la suba, vendés un segundo después de apretar y lo que no vendiste vale lo que valía a los quince minutos. No se descuentan comisiones y tu orden no mueve el precio: en la vida real te iría peor.',
        'No es un consejo financiero.',
      ],
    },
  },
  opening: (date: string, top: string, after: number, end: string) =>
    `La suba que se mueve detrás del título pasó el ${date}: $100 eran ${top} a los ${after} segundos y ${end} a los quince minutos.`,
  sources: 'Fuentes',
  events: 'Anuncios: La Sapienza',
  moreEvents: 'Anuncios: Ardia y Bluteau',
  trades: 'Operaciones: Binance',
  code: 'Código',
  close: 'Cerrar',
  loading: 'Trayendo las monedas…',
  failed: 'No pudimos traer las monedas. Revisá la conexión y probá otra vez.',
  retry: 'Probar otra vez',
}

const en: typeof es = {
  title: 'Would you sell in time?',
  titleLines: ['Would you', 'sell in time?'],
  beats: [
    'A group agrees on Telegram to buy the same coin at once.',
    'They all buy together and the price jumps.',
    'The organisers sell to whoever arrives late. And it falls.',
  ],
  spotted: (s) => `The detector flags it here, after ${s} seconds.`,
  task: 'You are the one who arrives late, with $100. Sell before it falls.',
  rival: 'You play against a detector: a model that learned from real scams.',
  purpose: 'If a rise looks staged, it warns you to stay out.',
  real: 'Five real coins, at the speed they had. Not all of them are scams.',
  about: 'How it works',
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
  turn: (n, of) => `Real case ${n} of ${of}`,
  speed: 'at the speed it had',
  rising: 'This coin has begun to rise.',
  arrives: (s) => `Your order arrives in ${s}.`,
  goal: 'Sell before it falls.',
  left: (t) => `${t} left.`,
  does: {
    watching: 'It is watching the rise.',
    out: 'It warned and stays out.',
    in: 'It bought with you. No warning yet.',
    kept: 'It watched for a minute and gave no warning. It keeps it.',
    selling: 'It warned and is selling.',
    sold: 'It warned and sold.',
  },
  waking: 'The rise has only just begun.',
  stamp: ['Looks', 'staged'],
  level: (score, from) => `Suspicion ${score} of 100. It warns from ${from}.`,
  most: (score, from) => `Its suspicion got to ${score} of 100. It warns from ${from}.`,
  because: (times) => `${times} times the usual changed hands.`,
  alarm: { long: 'The detector warns from this line', short: 'Alarm' },
  pressed: (at) => `You pressed at ${at}. The order takes one second.`,
  second: (from, to) => `You pressed at ${from} and got ${to}: the order took one second.`,
  kept: 'You took home',
  waited: 'If you had waited',
  marks: {
    long: {
      start: (was) => `The rise began here, at ${was}`,
      before: () => 'The detector had already warned',
      warned: (s) => `The detector warned here, ${s} s later`,
      bought: (s) => `You bought here, ${s} s late`,
      detectorSold: (at) => `The detector warned here and sold at ${at}`,
      sold: (at) => `You sold here, at ${at}`,
      top: (at) => `The highest: ${at}`,
      end: (at) => `After 15 minutes: ${at}`,
    },
    short: {
      start: (was) => `Began: ${was}`,
      before: () => 'Detector had warned',
      warned: () => 'Detector warned',
      bought: () => 'You bought: $100',
      detectorSold: (at) => `Detector sold: ${at}`,
      sold: (at) => `You sold: ${at}`,
      top: (at) => `Highest: ${at}`,
      end: (at) => `15 min: ${at}`,
    },
  },
  paid: 'You put in $100',
  two: '2 min',
  was: {
    scam: 'It was a scam.',
    missed: 'It was a scam, and the detector missed it.',
    alone: 'This one rose on its own.',
    wrong: 'This one rose on its own: a false alarm.',
  },
  winner: {
    you: {
      skipped: 'You beat the detector, which stayed out.',
      held: 'You beat the detector, which never sold.',
      sold: 'You beat the detector, which warned and sold.',
    },
    detector: {
      skipped: 'The detector beat you: it warned and stayed out.',
      held: 'The detector beat you. It gave no warning and never sold.',
      sold: 'The detector beat you: it warned and sold.',
    },
    even: {
      skipped: 'You tied with the detector, which stayed out.',
      held: 'You tied with the detector, which gave no warning.',
      sold: 'You tied with the detector, which warned and sold.',
    },
  },
  you: 'You',
  detector: 'Detector',
  never: 'Never selling',
  peak: 'Highest',
  did: {
    you: (s) => `sold at ${s}\u00a0s`,
    never: 'never sold',
    skipped: 'warned and did not buy',
    held: 'no warning, never sold',
    sold: (s) => `warned and sold at ${s}\u00a0s`,
    waited: 'after 15 minutes',
    top: (s) => (s < 1 ? 'as you bought' : `at ${s}\u00a0s`),
  },
  facts: {
    scam: (coin, date) => `${coin}, ${date}: a Telegram group told its members to buy it.`,
    cheaper: (share) => `In the hour before, somebody was already buying, ${share} cheaper than you.`,
    more: (times) => `In the hour before, somebody was already buying ${times} times the usual.`,
    alone: (coin, date) => `${coin}, ${date}: nobody recorded an announcement.`,
    caught: (when, times) => `The detector warned ${when}: in five seconds, ${times} times the usual changed hands.`,
    wrong: (when, times) => `The detector was wrong: it warned ${when}, because ${times} times the usual changed hands.`,
    quiet: (score, from) => `It did not look staged to the detector: its suspicion got to ${score} of 100, and it warns from ${from}.`,
    missed: (score, from) => `The detector missed it: its suspicion got to ${score} of 100, and it warns from ${from}.`,
    after: (s) => `after ${s} s`,
    ahead: 'before this rise',
  },
  sum: (put, got) => `You put in ${put} and took home ${got}.`,
  beat: 'You beat the detector.',
  beaten: 'The detector beat you.',
  even: 'You finished even.',
  stayed: {
    you: (held, of) => (held ? `never sold ${held} of ${of}` : 'sold all five'),
    detector: (stayed, of) => `did not buy ${stayed} of ${of}`,
    never: 'after 15 minutes',
  },
  coins: 'Your five coins',
  column: { coin: 'Coin', later: '15 min', top: 'Highest' },
  kinds: { pump: 'Scam', ordinary: 'Rose on its own' },
  lessonTitle: 'What you have just seen',
  lesson: [
    'It is called a pump and dump. A group agrees on Telegram to buy the same coin at once. The price jumps, and the organisers sell to whoever arrives late.',
  ],
  measured: (losing, pumps) =>
    `We measured ${pumps} real scams. In ${losing} of every 100, whoever bought five seconds late and waited fifteen minutes lost money.`,
  purposeTitle: 'What the detector is for',
  heeded: (warned, of, losing) =>
    `To stay out. It warned about ${warned} of these ${of}${losing ? `, and in ${losing} of those, whoever waited fifteen minutes lost money` : ''}.`,
  why: (caught, wait) =>
    `For a person, five seconds is already late. Of the scams it had never seen that rose 5% or more, it warned about ${caught} in every 100, half of them within ${wait} s.`,
  limits: 'It does not know when to sell and promises no profit. It recognises how a scam begins, and sometimes it warns for nothing.',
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
  aboutTitle: 'How it works',
  aboutText: {
    detector: {
      title: 'What the detector does',
      text: (caught, wait, wrong, from) => [
        'When a coin shoots up, it watches it second by second for one minute: how much it rises, how much is bought and how many trades there are, against the day before. It does not know the name, the date or what comes next.',
        'It is a machine learning model. It learned from earlier cases, scams and ordinary rises, and it answers a single question: does this rise look staged? It does not predict the top, nor when to sell.',
        `The square fills with its suspicion, from 0 to 100, and the bars under the price show it second by second. It is a score, not a probability. From ${from} on it warns, and the square is stamped: looks staged.`,
        'Its money comes from that. If it warns before your purchase goes through, it does not buy and keeps $100. If it warns afterwards, it sells, and its order takes one second like yours. If it never warns, it keeps the coin and gets what it is worth after fifteen minutes.',
        `On dates it had never seen, it warned about ${caught} of the scams that rose 5% or more, half of them within ${wait} s, and was wrong ${wrong} times per 100 days of one coin. The threshold of the alarm is a single one, set with dates before October 2020.`,
      ],
    },
    cases: {
      title: 'Where the cases come from',
      text: (opening) => [
        'Every price comes from the real trades that Binance publishes, from 2018 to 2022, a quarter of a second at a time. The scams are announcements by Telegram groups, collected by two research teams.',
        'Nobody picked the rounds by hand. A rule takes the ones that moved most, up or down. The scams go from the worst to the best for somebody who never sells. The others are the strongest rises at the moment of buying, on days without an announcement. That nobody recorded one does not prove there was no group behind them.',
        opening,
      ],
    },
    rules: {
      title: 'The rules',
      text: [
        'You buy five seconds after the rise begins, you sell one second after pressing, and whatever you did not sell is worth what it was worth at fifteen minutes. Fees are not taken off and your order does not move the price: in real life you would do worse.',
        'This is not financial advice.',
      ],
    },
  },
  opening: (date, top, after, end) =>
    `The rise that moves behind the title happened on ${date}: $100 was ${top} after ${after} seconds and ${end} after fifteen minutes.`,
  sources: 'Sources',
  events: 'Announcements: La Sapienza',
  moreEvents: 'Announcements: Ardia and Bluteau',
  trades: 'Trades: Binance',
  code: 'Code',
  close: 'Close',
  loading: 'Fetching the coins…',
  failed: 'We could not fetch the coins. Check your connection and try again.',
  retry: 'Try again',
}

export const WORDS = { es, en }
export type Words = typeof es

/** One sentence on what it was, and one on who won and why. */
export function verdict(o: Outcome, l: Language): string {
  const { was, winner: won } = WORDS[l]
  const { kind, detector } = o.round
  const rang = detector.action !== 'held'
  const what = kind === 'pump' ? (rang ? was.scam : was.missed) : rang ? was.wrong : was.alone
  return `${what} ${won[winner(o)][detector.action]}`
}

/** The five coins in one sentence, and who won. */
export function summary(outcomes: Outcome[], l: Language): string {
  const w = WORDS[l]
  const [you, detector] = [total(outcomes, 'you') * STAKE, total(outcomes, 'detector') * STAKE]
  const gap = Math.round(you) - Math.round(detector)
  return `${w.sum(money(outcomes.length * STAKE, l), money(you, l))} ${gap === 0 ? w.even : gap > 0 ? w.beat : w.beaten}`
}

/** How many times the usual, without figures that nobody reads. */
export const times = (n: number, l: Language) => (n < 1000 ? Math.round(n) : Math.round(n / 100) * 100).toLocaleString(place[l])
/** A score as it is read: from 0 to 100. The line is rounded up, so that no score under it looks like an alarm. */
export const hundred = (score: number) => Math.floor(score * 100)
export const line = (threshold: number) => Math.ceil(threshold * 100)

/** What there is to know about this coin: what it was, what the detector saw, and who was already in. */
export function facts(r: Round, doc: Document, l: Language): string[] {
  const f = WORDS[l].facts
  const date = day(r.boughtAt, l)
  const d = r.detector
  const pump = r.kind === 'pump'
  const seen = () => {
    if (d.action === 'held') return (pump ? f.missed : f.quiet)(hundred(mostSuspicion(r)), line(doc.facts.detector.threshold))
    const late = d.index + doc.waitSteps
    return (pump ? f.caught : f.wrong)(late < 0 ? f.ahead : f.after(Math.round(late / SECOND)), times(d.timesUsual, l))
  }
  const usual = Math.round(r.before?.timesUsual ?? 0)
  const early = !r.before || usual < 2 ? [] : r.before.price < 0.95 ? [f.cheaper(percent(1 - r.before.price))] : [f.more(usual.toLocaleString(place[l]))]
  return [(pump ? f.scam : f.alone)(r.coin, date), seen(), ...early]
}
