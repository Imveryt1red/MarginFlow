/** Локация: разведка, события и возвращение. */
import { BALANCE } from '../data/balance.ts'
import type { AnomalyId, ArtifactId, EnemyId, EventId, LocationId, MeetingId } from '../data/ids.ts'
import { ANOMALIES } from '../data/anomalies.ts'
import { LOCATION_IDS, LOCATIONS } from '../data/locations.ts'
import { MEETINGS } from '../data/people.ts'
import { startCombat } from './combat.ts'
import { die } from './death.ts'
import type { Game, Rules } from './game.ts'

/** Локация открыта, если предыдущая разведана полностью. */
export function isOpen(game: Game, id: LocationId): boolean {
  const before = LOCATION_IDS[LOCATION_IDS.indexOf(id) - 1]
  return !before || game.data.progress[before] >= 100
}

export function placeOf(game: Game): LocationId {
  if (!game.data.place) throw new Error('Герой на базе')
  return game.data.place
}

/** Разведка продвинулась: событие осталось позади. */
export function advance(game: Game): void {
  const id = placeOf(game)
  const { progress } = game.data
  if (progress[id] >= 100) return
  progress[id] = Math.min(100, progress[id] + game.random.between(BALANCE.locations[id].step))
  if (progress[id] < 100) return
  const next = LOCATION_IDS[LOCATION_IDS.indexOf(id) + 1]
  if (next) game.say(`${LOCATIONS[id].name}: разведано всё.`, `Открыто: ${LOCATIONS[next].name}`, 'good')
  else game.say(`${LOCATIONS[id].name}: разведано всё. Дальше только гроза.`)
}

export const location: Rules<'location'> = {
  act: {
    explore,
    detector: (game) => game.enter({ name: 'detector' }),
    inventory: (game) => game.enter({ name: 'list', list: 'bag', index: 0 }),
    leave(game) {
      game.data.place = null
      game.data.signal = null
      game.enter({ name: 'base' })
      game.say('Вы вернулись на полустанок «Тихая-1».')
    },
  },
  blocked(game) {
    const { stamina } = game.data
    const need = BALANCE.explore.stamina
    return {
      ...(stamina < need && { explore: `Нет сил: нужно ${need} выносливости, есть ${stamina}. Поешьте или вернитесь.` }),
      ...(!game.data.signal && { detector: 'Детектор молчит. Сигнал ловится во время разведки.' }),
    }
  },
}

const EVENTS: Record<EventId, (game: Game, id: LocationId) => void> = {
  nothing(game, id) {
    game.say(game.random.pick(LOCATIONS[id].nothing), `Выносливость −${BALANCE.explore.stamina}`, 'bad')
    advance(game)
  },
  find(game, id) {
    const found = game.loot(BALANCE.locations[id].finds)
    game.say(game.random.pick(LOCATIONS[id].places), found, 'good', 'find')
    advance(game)
  },
  signal(game, id) {
    const { slots } = BALANCE.detector
    const slot = Math.floor(slots / 2)
    const others = Array.from({ length: slots }, (_, i) => i).filter((i) => i !== slot)
    game.data.signal = {
      artifact: game.random.weighted<ArtifactId>(BALANCE.locations[id].artifacts),
      target: game.random.pick(others), slot, moves: BALANCE.locations[id].detectorMoves,
    }
    game.say('Детектор поймал сигнал артефакта.', 'Включите детектор', 'warn')
    advance(game)
  },
  enemy: (game, id) => startCombat(game, game.random.weighted<EnemyId>(BALANCE.locations[id].enemies)),
  anomaly(game, id) {
    const anomaly = game.random.weighted<AnomalyId>(BALANCE.locations[id].anomalies)
    game.enter({ name: 'anomaly', anomaly, mapped: false })
    game.say(ANOMALIES[anomaly].appears)
  },
  meeting(game, id) {
    const meeting = game.random.weighted<MeetingId>(BALANCE.locations[id].meetings)
    game.enter({ name: 'list', list: 'meeting', index: 0, meeting })
    game.say(MEETINGS[meeting].appears)
  },
}

function explore(game: Game): void {
  const id = placeOf(game)
  const rules = BALANCE.locations[id]
  game.change('stamina', -BALANCE.explore.stamina)
  game.change('hunger', BALANCE.explore.hunger + game.bonus('hunger'))
  game.change('radiation', game.random.between(rules.radiation) + game.bonus('radiation'))
  game.show('walk')
  if (suffer(game)) return
  const events = { ...rules.events }
  if (game.data.signal) events.signal = 0 // один сигнал за раз
  EVENTS[game.random.weighted(events)](game, id)
}

/** Сильный голод и облучение бьют по здоровью. true — герой не выдержал. */
function suffer(game: Game): boolean {
  const { hungerPain, radiationPain } = BALANCE
  if (game.data.hunger >= hungerPain.from) {
    game.say('От голода темнеет в глазах.', game.changeText('health', -hungerPain.health), 'bad', 'hurt')
  }
  if (game.data.radiation >= radiationPain.from) {
    game.say('От облучения ломит кости.', game.changeText('health', -radiationPain.health), 'bad', 'hurt')
  }
  if (game.data.health > 0) return false
  die(game)
  return true
}
