import type { ItemId } from '../data/ids.ts'
import { ITEMS } from '../data/items.ts'

/** «Здоровье −5»: так изменения пишутся во всей игре. */
export const signed = (name: string, value: number, unit = ''): string =>
  `${name} ${value < 0 ? '−' : '+'}${Math.abs(value)}${unit}`

export const itemGain = (item: ItemId | 'money', count: number): string =>
  signed(item === 'money' ? 'Жетоны' : ITEMS[item].name, count)
