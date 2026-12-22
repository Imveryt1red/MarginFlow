/** Встреча в вылазке: с человеком можно договориться, разойтись или подраться. */
import { BALANCE, type Deal } from '../data/balance.ts'
import type { ItemId, MeetingId } from '../data/ids.ts'
import { ITEMS } from '../data/items.ts'
import { MEETINGS, type Choice } from '../data/people.ts'
import { startCombat } from './combat.ts'
import type { Game } from './game.ts'
import { advance } from './location.ts'
import { itemGain } from './text.ts'

type Goods = NonNullable<Deal['take']>
const entries = (goods: Goods = {}) => Object.entries(goods) as [ItemId | 'money', number][]

export const dealOf = (meeting: MeetingId, choice: Choice): Deal => BALANCE.meetings[meeting][choice.id]

export function choiceBlocked(game: Game, deal: Deal): string {
  for (const [item, need] of entries(deal.take)) {
    if (item === 'money' && game.data.money < need) return `Не хватает жетонов: нужно ${need}, есть ${game.data.money}.`
    if (item !== 'money' && game.count(item) < need) return `У вас нет такого предмета: ${ITEMS[item].name}.`
  }
  return ''
}

export function choose(game: Game, meeting: MeetingId, choice: Choice): void {
  const deal = dealOf(meeting, choice)
  if (deal.peace !== undefined && !game.random.chance(deal.peace)) return attack(game, meeting, choice.bad)
  const changes: string[] = []
  for (const [item, count] of entries(deal.take)) {
    game.give(item, -count)
    changes.push(itemGain(item, -count))
  }
  for (const [item, count] of entries(deal.give)) {
    game.give(item, count)
    changes.push(itemGain(item, count))
  }
  game.enter({ name: 'location' })
  game.say(choice.good, changes.join(', '), deal.give ? 'good' : 'warn')
  advance(game)
}

export function attack(game: Game, meeting: MeetingId, words = 'Вы вскинули оружие первым.'): void {
  startCombat(game, MEETINGS[meeting].who, words)
}

export function walkAway(game: Game): void {
  game.enter({ name: 'location' })
  game.say('Вы свернули с тропы. Разведка не продвинулась.')
}
