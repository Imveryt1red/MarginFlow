/** Торговля. Цена продажи всегда ниже цены покупки, жетоны и товар у торговца ограничены. */
import { BALANCE } from '../data/balance.ts'
import type { ItemId } from '../data/ids.ts'
import { ITEMS } from '../data/items.ts'
import type { Game } from './game.ts'
import { signed } from './text.ts'

export const buyPrice = (item: ItemId): number => BALANCE.trade.goods[item].price
export const sellPrice = (item: ItemId): number => Math.floor(buyPrice(item) * BALANCE.trade.sellShare)
export const packSize = (item: ItemId): number => BALANCE.trade.goods[item].pack

export const packName = (item: ItemId): string =>
  packSize(item) > 1 ? `${ITEMS[item].name}, ${packSize(item)} шт.` : ITEMS[item].name

/** Почему покупка не состоится. Пусто — можно покупать. */
export function buyBlocked(game: Game, item: ItemId): string {
  if (!game.data.shop.stock[item]) return 'Товар кончился. Завтра Фрол привезёт ещё.'
  const price = buyPrice(item)
  return game.data.money < price ? `Не хватает жетонов: нужно ${price}, есть ${game.data.money}.` : ''
}

export function sellBlocked(game: Game, item: ItemId): string {
  const pack = packSize(item)
  if (game.count(item) < pack) return `Фрол берёт такое только по ${pack} штук.`
  const { money } = game.data.shop
  return money < sellPrice(item) ? `У Фрола осталось жетонов: ${money}. Завтра будут ещё.` : ''
}

export function buy(game: Game, item: ItemId): void {
  const reason = buyBlocked(game, item)
  if (reason) return game.say(reason)
  const price = buyPrice(item)
  const { shop } = game.data
  game.give('money', -price)
  shop.money += price
  shop.stock[item] = shop.stock[item]! - 1
  game.give(item, packSize(item))
  game.say(`Куплено: ${packName(item)}.`, signed('Жетоны', -price), 'warn')
}

export function sell(game: Game, item: ItemId): void {
  const reason = sellBlocked(game, item)
  if (reason) return game.say(reason)
  const price = sellPrice(item)
  const { shop } = game.data
  game.give(item, -packSize(item))
  shop.stock[item] = (shop.stock[item] ?? 0) + 1
  shop.money -= price
  game.give('money', price)
  game.say(`Продано: ${packName(item)}.`, signed('Жетоны', price), 'good')
}
