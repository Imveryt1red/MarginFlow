/** По одному сохранению на каждый экран игры: для проверки в браузере и скриншотов. */
import { ANOMALIES } from '../src/data/anomalies.ts'
import { BALANCE } from '../src/data/balance.ts'
import { ENEMIES } from '../src/data/enemies.ts'
import type { AnomalyId, EnemyId, LocationId, MeetingId, PersonId } from '../src/data/ids.ts'
import { LOCATIONS } from '../src/data/locations.ts'
import { MEETINGS } from '../src/data/people.ts'
import { newGame, pack, unpack } from '../src/rules/save.ts'
import type { GameData, LogEntry } from '../src/rules/types.ts'

const PROGRESS = { forest: 100, village: 100, factory: 100, swamp: 45 }

function state(changes: Partial<GameData>, ...log: LogEntry[]): GameData {
  const data: GameData = {
    ...newGame(7), health: 72, stamina: 58, radiation: 14, hunger: 35, money: 1240, day: 3,
    bag: { ammo: 18, medkit: 2, food: 3, bolt: 7, hollow_nut: 1, glass_moss: 2 },
    worn: ['warm_stone', 'thunder_tear'], progress: { ...PROGRESS }, ...changes, log,
  }
  if (!unpack(pack(data))) throw new Error(`Негодное состояние: ${JSON.stringify(data.state)}`)
  return data
}

const at = (place: LocationId, changes: Partial<GameData>, ...log: LogEntry[]) =>
  state({ place, state: { name: 'location' }, ...changes }, { text: LOCATIONS[place].arrive }, ...log)

const anomaly = (place: LocationId, id: AnomalyId, changes: Partial<GameData> = {}, mapped = false) =>
  at(place, { state: { name: 'anomaly', anomaly: id, mapped }, ...changes }, { text: ANOMALIES[id].appears },
    ...(mapped ? [{ text: ANOMALIES[id].bolt, change: 'Болты −1', tone: 'warn' } as const] : []))

const fight = (place: LocationId, enemy: EnemyId, health: number, strong: boolean, changes: Partial<GameData> = {}) =>
  at(place, { state: { name: 'combat', enemy, health, strong, stunned: 0, corroded: 0 }, ...changes }, { text: ENEMIES[enemy].appears },
    ...(strong ? [{ text: ENEMIES[enemy].prepares, change: 'Защищайтесь!', tone: 'warn' } as const] : []))

const person = (id: PersonId, changes: Partial<GameData> = {}) =>
  state({ state: { name: 'list', list: 'person', index: 0, person: id }, ...changes }, { text: 'Вы подсели к костру.' })

const meeting = (place: LocationId, id: MeetingId, changes: Partial<GameData> = {}) =>
  at(place, { state: { name: 'list', list: 'meeting', index: 0, meeting: id }, ...changes }, { text: MEETINGS[id].appears })

const everything = Object.fromEntries(Object.keys(BALANCE.trade.goods).map((id) => [id, 12]))

export const SCREENS: Record<string, GameData> = {
  base: state({}, { text: 'Вы вернулись на полустанок «Тихая-1».' }, { text: 'Вы выспались в вагоне. Настал день 3.', change: 'Здоровье +25', tone: 'good' }),
  forest: at('forest', { progress: { forest: 35, village: 0, factory: 0, swamp: 0 } },
    { text: 'В дупле лежал свёрток.', change: 'Тушёнка +1', tone: 'good' }, { text: LOCATIONS.forest.nothing[0], change: 'Выносливость −10', tone: 'bad' }),
  village: at('village', { signal: { artifact: 'quiet_note', target: 5, slot: 3, moves: 5 } }, { text: 'Детектор поймал сигнал артефакта.', change: 'Включите детектор', tone: 'warn' }),
  factory: at('factory', { hunger: 84, health: 41 }, { text: 'От голода темнеет в глазах.', change: 'Здоровье −4', tone: 'bad' }),
  swamp: at('swamp', { stamina: 6, radiation: 61 }, { text: 'От облучения ломит кости.', change: 'Здоровье −4', tone: 'bad' }),
  detector: at('forest', { state: { name: 'detector' }, signal: { artifact: 'warm_stone', target: 4, slot: 3, moves: 4 } }, { text: 'Щелчки стали чаще.', change: 'Ходов: 4', tone: 'good' }),
  fire: anomaly('village', 'fire'),
  electric: anomaly('factory', 'electric', {}, true),
  gravity: anomaly('forest', 'gravity', { stamina: 8 }),
  acid: anomaly('swamp', 'acid', { bag: { ammo: 4 } }),
  kolyuchnik: fight('forest', 'kolyuchnik', 38, true),
  topyanik: fight('swamp', 'topyanik', 74, false),
  molchun: fight('factory', 'molchun', 95, true),
  marauder: fight('village', 'marauder', 22, false, { bag: { medkit: 1 } }),
  deserter: fight('factory', 'deserter', 41, false, { health: 18, bag: { ammo: 6 } }),
  buy: state({ state: { name: 'list', list: 'buy', index: 1 } }, { text: 'Куплено: Патроны, 10 шт.', change: 'Жетоны −60', tone: 'warn' }),
  sell: state({ state: { name: 'list', list: 'sell', index: 1 }, bag: everything }, { text: 'Продано: Пустой орех.', change: 'Жетоны +150', tone: 'good' }),
  bag: state({ state: { name: 'list', list: 'bag', index: 2 } }, { text: 'Вы повесили на пояс: Слеза грома.' }),
  travel: state({ state: { name: 'list', list: 'travel', index: 0 }, progress: { forest: 100, village: 40, factory: 0, swamp: 0 } }, { text: 'Осип развернул карту.' }),
  people: state({ state: { name: 'list', list: 'people', index: 0 } }, { text: 'Вы подсели к костру.' }),
  medic: person('medic'),
  guide: person('guide', { quests: { ...newGame(1).quests, guide: { index: 0, taken: true, killed: true } } }),
  trader: person('trader', { quests: { ...newGame(1).quests, trader: { index: 1, taken: true, killed: false } } }),
  toll: meeting('village', 'toll'),
  hungry: meeting('factory', 'hungry'),
  wounded: meeting('forest', 'wounded', { bag: { ammo: 3 } }),
}
