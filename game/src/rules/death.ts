/** Гибель: герой приходит в себя на базе без части вещей из рюкзака. */
import { BALANCE } from '../data/balance.ts'
import { ITEM_IDS, ITEMS } from '../data/items.ts'
import { newDay } from './base.ts'
import type { Game } from './game.ts'

export function die(game: Game): void {
  const { data } = game
  const rules = BALANCE.death
  data.health = 0
  game.say('Вы упали, в глазах потемнело.', undefined, 'bad', 'die')

  const lost: string[] = []
  for (const id of ITEM_IDS) {
    // Дробная часть решается броском: из одной вещи теряется либо ноль, либо одна.
    const count = Math.floor(game.count(id) * rules.lostShare + game.random.next())
    if (count === 0) continue
    game.give(id, -count)
    lost.push(count > 1 ? `${ITEMS[id].name} ×${count}` : ITEMS[id].name)
  }

  data.place = null
  data.signal = null
  data.health = Math.min(rules.health, game.limit('health'))
  data.stamina = Math.min(rules.stamina, game.limit('stamina'))
  data.radiation = Math.min(rules.radiationMax, data.radiation)
  data.hunger = Math.min(rules.hungerMax, data.hunger)
  newDay(game)
  game.enter({ name: 'base' })
  game.say('Осип нашёл вас на тропе и дотащил до базы.')
  const shown = lost.slice(0, 3).join(', ') + (lost.length > 3 ? ' и другое' : '')
  if (lost.length) game.say('Часть вещей пропала:', shown, 'bad')
}
