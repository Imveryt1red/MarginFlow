/** Новая игра и сохранение. Повреждённая запись не ломает игру: unpack вернёт null. */
import { BALANCE } from '../data/balance.ts'
import type { ItemId } from '../data/ids.ts'
import { ANOMALIES } from '../data/anomalies.ts'
import { ENEMIES } from '../data/enemies.ts'
import { isArmor, isArtifact, isWeapon, ITEMS } from '../data/items.ts'
import { LOCATION_IDS, LOCATIONS } from '../data/locations.ts'
import { MEETINGS, PEOPLE, PERSON_IDS } from '../data/people.ts'
import { Game } from './game.ts'
import { listData } from './lists.ts'
import type { GameData } from './types.ts'

const VERSION = 1

export function newGame(seed: number): GameData {
  const { bag, ...start } = BALANCE.start
  return {
    version: VERSION, seed: seed >>> 0, ...start, bag: { ...bag }, worn: [], day: 1,
    shop: { money: BALANCE.trade.money, stock: { ...BALANCE.trade.stock } },
    progress: { forest: 0, village: 0, factory: 0, swamp: 0 },
    quests: {
      trader: { index: 0, taken: false, killed: false },
      medic: { index: 0, taken: false, killed: false },
      guide: { index: 0, taken: false, killed: false },
    },
    place: null, signal: null, state: { name: 'base' },
    log: [
      { text: 'Гроза над лесом застыла третий год назад.' },
      { text: 'Вы на полустанке «Тихая-1». Кнопка «В путь» ведёт в вылазку.' },
    ],
  }
}

export const pack = (data: GameData): string => JSON.stringify(data)

export function unpack(text: string): GameData | null {
  try {
    const data = JSON.parse(text) as GameData
    if (!isWhole(data)) return null
    // Последняя проверка: по этим данным действительно можно собрать экран.
    const game = new Game(data)
    game.blocked()
    if (data.state.name === 'list') listData(game, data.state)
    return data
  } catch {
    return null
  }
}

const whole = (value: unknown, max = Number.MAX_SAFE_INTEGER): boolean =>
  Number.isInteger(value) && (value as number) >= 0 && (value as number) <= max
const known = (table: object, key: unknown): boolean => typeof key === 'string' && Object.hasOwn(table, key)
const counts = (bag: object): boolean => Object.entries(bag).every(([id, count]) => known(ITEMS, id) && whole(count))

function isWhole(d: GameData): boolean {
  const game = new Game(d)
  return d.version === VERSION
    && whole(d.seed) && whole(d.money) && whole(d.day) && d.day > 0
    && known(ITEMS, d.weapon) && isWeapon(d.weapon as ItemId) && known(ITEMS, d.armor) && isArmor(d.armor as ItemId)
    && Array.isArray(d.worn) && d.worn.length <= BALANCE.artifactsWorn && d.worn.every((id) => known(ITEMS, id) && isArtifact(id))
    && whole(d.health, game.limit('health')) && d.health > 0 && whole(d.stamina, game.limit('stamina'))
    && whole(d.radiation, 100) && whole(d.hunger, 100)
    && counts(d.bag) && whole(d.shop.money) && counts(d.shop.stock)
    && LOCATION_IDS.every((id) => whole(d.progress[id], 100))
    && PERSON_IDS.every((id) => whole(d.quests[id].index) && typeof d.quests[id].taken === 'boolean' && typeof d.quests[id].killed === 'boolean')
    && (d.place === null || known(LOCATIONS, d.place))
    && (d.signal === null || isSignal(d.signal))
    && isState(d)
    && Array.isArray(d.log) && d.log.every((entry) => typeof entry.text === 'string')
}

function isSignal(signal: NonNullable<GameData['signal']>): boolean {
  const last = BALANCE.detector.slots - 1
  return known(ITEMS, signal.artifact) && isArtifact(signal.artifact)
    && whole(signal.target, last) && whole(signal.slot, last) && whole(signal.moves)
}

function isState({ state, place, signal }: GameData): boolean {
  switch (state.name) {
    case 'base': return place === null
    case 'location': return place !== null
    case 'detector': return place !== null && signal !== null
    case 'anomaly': return place !== null && known(ANOMALIES, state.anomaly) && typeof state.mapped === 'boolean'
    case 'combat':
      return place !== null && known(ENEMIES, state.enemy) && whole(state.health, BALANCE.enemies[state.enemy].health)
        && state.health > 0 && typeof state.strong === 'boolean' && whole(state.stunned) && whole(state.corroded)
    case 'list':
      if (!whole(state.index)) return false
      if (state.list === 'bag') return true
      if (state.list === 'meeting') return place !== null && known(MEETINGS, state.meeting)
      return place === null && (state.list !== 'person' || known(PEOPLE, state.person))
    default: return false
  }
}
