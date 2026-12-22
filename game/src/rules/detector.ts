/** Поиск артефакта: чем он ближе, тем сильнее сигнал. */
import { BALANCE } from '../data/balance.ts'
import type { AnomalyId } from '../data/ids.ts'
import { ANOMALIES } from '../data/anomalies.ts'
import { ITEMS } from '../data/items.ts'
import type { Game, Rules } from './game.ts'
import { placeOf } from './location.ts'
import type { Signal } from './types.ts'

export function signalOf(game: Game): Signal {
  if (!game.data.signal) throw new Error('Сигнала нет')
  return game.data.signal
}

/** Сила сигнала: 4 — артефакт под ногами, 0 — тишина. */
export const signalLevel = ({ slot, target }: Signal): number => Math.max(0, 4 - Math.abs(slot - target))

export const detector: Rules<'detector'> = {
  act: {
    left: (game) => step(game, -1),
    right: (game) => step(game, 1),
    take,
    stow(game) {
      const lost = signalOf(game).moves === 0
      if (lost) game.data.signal = null // иначе он мешал бы поймать новый
      game.enter({ name: 'location' })
      game.say(lost ? 'Вы убрали детектор. Сигнал пропал.' : 'Вы убрали детектор. Сигнал ещё ловится.')
    },
  },
  blocked(game) {
    const { slot, moves } = signalOf(game)
    const tired = moves === 0 ? 'Ходы кончились: берите здесь или убирайте детектор.' : ''
    const left = tired || (slot === 0 ? 'Левее не пройти.' : '')
    const right = tired || (slot === BALANCE.detector.slots - 1 ? 'Правее не пройти.' : '')
    return { ...(left && { left }), ...(right && { right }) }
  },
}

function step(game: Game, by: number): void {
  const signal = signalOf(game)
  const before = signalLevel(signal)
  signal.slot += by
  signal.moves -= 1
  const now = signalLevel(signal)
  const text = now === 4 ? 'Детектор трещит без остановки.'
    : now > before ? 'Щелчки стали чаще.'
      : now < before ? 'Щелчки стали реже.' : 'Детектор молчит.'
  game.say(text, `Ходов: ${signal.moves}`, now > before ? 'good' : 'warn')
}

function take(game: Game): void {
  const signal = signalOf(game)
  game.data.signal = null
  if (signal.slot === signal.target) {
    game.give(signal.artifact, 1)
    game.say('Вы подняли артефакт.', `${ITEMS[signal.artifact].name} +1`, 'good', 'find')
    game.enter({ name: 'location' })
    return
  }
  if (game.random.chance(BALANCE.detector.mistakeAnomaly)) {
    const anomaly = game.random.weighted<AnomalyId>(BALANCE.locations[placeOf(game)].anomalies)
    game.say('Вы ошиблись местом. Сигнал пропал.')
    game.enter({ name: 'anomaly', anomaly, mapped: false })
    game.say(ANOMALIES[anomaly].appears)
    return
  }
  game.say('Вы сжали пустоту. Сигнал пропал.')
  game.enter({ name: 'location' })
}
