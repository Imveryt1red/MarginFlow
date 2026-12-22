/** База: торговец, люди, отдых и дорога. */
import { BALANCE } from '../data/balance.ts'
import type { Game, Rules } from './game.ts'
import type { StateOf } from './types.ts'

const open = (list: StateOf<'list'>['list'], index = 0) => (game: Game) => game.enter({ name: 'list', list, index })

export const base: Rules<'base'> = {
  act: {
    trade: open('buy', 1), // первая строка переключает на продажу
    talk: open('people'),
    travel: open('travel'),
    rest(game) {
      const { rest } = BALANCE
      newDay(game)
      game.change('radiation', rest.radiation)
      game.change('hunger', rest.hunger)
      game.change('stamina', game.limit('stamina'))
      const health = game.changeText('health', rest.health)
      game.say(`Вы выспались в вагоне. Настал день ${game.data.day}.`, health || 'Силы восстановлены', 'good', 'heal')
      if (game.data.hunger >= BALANCE.hungerPain.from) game.say('Живот сводит от голода.', 'Поешьте перед дорогой', 'warn')
    },
  },
  blocked: () => ({}),
}

/** Новый день: Фрол привозит жетоны и товар. */
export function newDay(game: Game): void {
  game.data.day += 1
  game.data.shop = { money: BALANCE.trade.money, stock: { ...BALANCE.trade.stock } }
}
