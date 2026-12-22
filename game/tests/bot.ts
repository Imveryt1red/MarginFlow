/** Игрок-автомат: играет теми же кнопками, что и человек, и видит только то, что видно на экране. */
import type { ItemId } from '../src/data/ids.ts'
import { isArtifact, ITEM_IDS, ITEMS } from '../src/data/items.ts'
import { signalLevel, signalOf } from '../src/rules/detector.ts'
import type { Game } from '../src/rules/game.ts'
import { listData } from '../src/rules/lists.ts'
import { buyPrice } from '../src/rules/trade.ts'
import type { ActionId, Beat } from '../src/rules/types.ts'

interface Memory { level?: number; step?: 'left' | 'right' }

/** Ход в вылазке. На базе возвращает null. */
export function forayMove(game: Game, memory: Memory): ActionId | null {
  const { data, state } = game
  const can = game.blocked()
  const health = data.health / game.limit('health')
  switch (state.name) {
    case 'base': return null
    case 'location':
      if (!can.detector) return 'detector'
      if (health < 0.45 && game.count('medkit')) return 'inventory'
      if (can.explore && game.count('food')) return 'inventory'
      // Без патронов идут дальше, только если купить их не на что.
      if (game.count('ammo') < 3 && data.money >= buyPrice('ammo')) return 'leave'
      return can.explore || health < 0.35 ? 'leave' : 'explore'
    case 'detector': return detectorMove(game, memory)
    case 'anomaly':
      if (!can.bolt) return 'bolt'
      if (!can.bypass) return 'bypass'
      return 'retreat'
    case 'combat':
      if (state.strong) return 'defend'
      if (health < 0.35 && !can.medkit) return 'medkit'
      return can.attack || health < 0.2 ? 'flee' : 'attack'
    case 'list': {
      if (state.list !== 'bag') return state.list === 'meeting' && !can.select ? 'select' : 'close'
      const wanted = health < 0.7 && game.count('medkit') ? 'medkit'
        : data.stamina <= game.limit('stamina') - 25 && game.count('food') ? 'food' : null
      return wanted ? seek(game, ITEMS[wanted].name) : 'close'
    }
  }
}

/** Первый шаг вправо; если сигнал слабеет — разворот. */
function detectorMove(game: Game, memory: Memory): ActionId {
  const level = signalLevel(signalOf(game))
  if (level === 4) {
    memory.level = undefined
    return 'take'
  }
  if (memory.level === undefined) memory.step = 'right'
  else if (level < memory.level) memory.step = memory.step === 'right' ? 'left' : 'right'
  memory.level = level
  if (!game.blocked()[memory.step!]) return memory.step!
  memory.level = undefined
  return 'stow'
}

/** Листает список до строки и выбирает её. */
export function seek(game: Game, name: string): ActionId {
  if (game.state.name !== 'list') throw new Error('Список не открыт')
  const { rows, selected } = listData(game, game.state)
  const at = rows.findIndex((row) => row.name.includes(name))
  if (at < 0) return 'close'
  return at === selected ? (game.blocked().select ? 'close' : 'select') : 'next'
}

export type Press = (id: ActionId) => Beat[]

/** Вылазка целиком: дорога от базы до возвращения. */
export function foray(game: Game, place: string, press: Press = (id) => game.act(id)): void {
  press('travel')
  while (game.state.name === 'list') press(seek(game, place))
  const memory: Memory = {}
  for (let move = forayMove(game, memory); move; move = forayMove(game, memory)) press(move)
}

/** Дела на базе: продать лишнее, купить нужное, подлечиться. */
export function baseChores(game: Game, press: Press = (id) => game.act(id)): void {
  const enough: Partial<Record<ItemId, number>> = { medkit: 3, food: 3, bolt: 5, ammo: 20 }
  press('trade')
  const inList = (list: string) => game.state.name === 'list' && game.state.list === list
  for (const id of ITEM_IDS.filter(isArtifact)) {
    while (game.count(id) > 0) {
      if (inList('buy')) press('prev')
      if (inList('buy')) press('select')
      const move = seek(game, ITEMS[id].name)
      if (move === 'close') break
      press(move)
    }
  }
  if (inList('sell')) {
    while (inList('sell')) press(seek(game, 'Вернуться к покупкам'))
  }
  for (const [id, need] of Object.entries(enough) as [ItemId, number][]) {
    while (inList('buy') && game.count(id) < need) {
      const move = seek(game, ITEMS[id].name)
      if (move === 'close') break
      press(move)
    }
  }
  press('close')
  if (game.data.health < game.limit('health') * 0.9 || game.data.stamina < game.limit('stamina')) press('rest')
}
